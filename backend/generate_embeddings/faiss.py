import pandas as pd
import pyarrow.parquet as pq
import argparse
from tqdm import tqdm
from transformers import AutoTokenizer, AutoModel
import faiss
import numpy as np
from sklearn.preprocessing import normalize
import torch
import os
from typing import List


class FaissUMLS:
    def __init__(self, model_path: str = '/out/sapbert_model', embeddings_path: str = 'data/raw/text_embs_20.parquet'):
        """
        Initializes the Search Engine, loading embeddings and setting up the FAISS index.

        Args:
            embeddings_path (str): Path to the Parquet file containing the embeddings.
        """
        print("Initializing Search Engine...")

        print(f"Loading embedding model from: {model_path}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}")
        self.model = AutoModel.from_pretrained(model_path).to(self.device)
        print("Embedding model loaded.")

        # Load and preprocess embeddings
        self.embeddings_df = self._load_and_preprocess_embeddings(embeddings_path)
        if "Text_Embs" not in self.embeddings_df.columns:
            raise ValueError("Parquet does not contain required column 'Text_Embs'.")

        self.ontology_embs_normalized = np.array(self.embeddings_df["Text_Embs"].values.tolist(), dtype=np.float32)
        # L2 Normalize the entire ontology_embs dataset (defensive; should already be normalized)
        self.ontology_embs_normalized = normalize(self.ontology_embs_normalized, axis=1, norm='l2')

        # Create FAISS index
        self.index = self._create_faiss_index(self.ontology_embs_normalized)

        print("Search Engine initialized successfully.")

    def _load_and_preprocess_embeddings(self, path: str) -> pd.DataFrame:
        """
        Loads embeddings from a Parquet file and returns a DataFrame.
        """
        print(f"Loading embeddings from: {path}")
        parquet = pq.ParquetFile(path)
        embeddings = pd.DataFrame()
        for batch in tqdm(parquet.iter_batches(batch_size=1000), desc="Loading embeddings"):
            embeddings = pd.concat([embeddings, batch.to_pandas(types_mapper=None)], ignore_index=True)

        # Ensure optional columns exist for downstream code
        for col in ["Name", "Scale", "Description"]:
            if col not in embeddings.columns:
                # Only warn for optional Description; Name/Scale are strongly expected if you wrote them in Parquet
                if col == "Description":
                    embeddings[col] = None
                else:
                    print(f"Warning: expected column '{col}' not found in embeddings parquet.")
        print(f"Loaded {len(embeddings)} embeddings.")
        return embeddings

    def _create_faiss_index(self, embeddings: np.ndarray) -> faiss.IndexFlatIP:
        """
        Creates and populates a FAISS IndexFlatIP.
        """
        d = embeddings.shape[1]  # Dimension of the embeddings
        index = faiss.IndexFlatIP(d)
        index.add(embeddings)
        print(f'FAISS index populated with {index.ntotal} embeddings.')
        return index

    def _store_faiss_index(self, file_path: str = 'out/faiss_index.bin'):
        """
        Stores FAISS index into a .bin file.
        """
        if os.path.exists(file_path):
            os.remove(file_path)
        print(f"Storing FAISS index into: {file_path}")
        faiss.write_index(self.index, file_path)

    def _map_metadata(self, output: str):
        """
        Writes a CSV metadata file. Includes Description if available.
        """
        # Choose columns in a stable order and only those that exist
        desired_order: List[str] = ["Name", "Description", "Scale"]
        present = [c for c in desired_order if c in self.embeddings_df.columns]
        if not present:
            raise ValueError("No metadata columns found to write.")

        print(f"Writing metadata to: {output} (columns: {present})")
        self.embeddings_df[present].to_csv(output, index=False)
