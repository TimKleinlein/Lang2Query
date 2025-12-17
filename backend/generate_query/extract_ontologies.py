import argparse
import pandas as pd
from transformers import AutoTokenizer, AutoModel
import faiss
import numpy as np
from sklearn.preprocessing import normalize
import torch
import os


class SearchEngine:
    def __init__(self, model_path: str, faiss_index_path: str, metadata_path: str):
        """
            Load Embedding model, metadata and FAISS index.
        """
        print(f"Loading embedding model from: {model_path}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = AutoModel.from_pretrained(model_path).to(self.device)
        print("Embedding model loaded.")

        print(f"Loading metadata from: {metadata_path}")
        self.metadata = pd.read_csv(metadata_path)
        print("Metadata loaded.")


        print(f"Loading FAISS index from: {faiss_index_path}")
        self.faiss_index = faiss.read_index(faiss_index_path)
        print("FAISS index loaded.")


    def embed_query(self, query: str) -> np.ndarray:
        """
            Embeds a single query string using SapBERT.
            The output embedding is L2 normalized.
        """
        self.model.eval()
        with torch.no_grad():
            input_tensor = self.tokenizer(query, return_tensors="pt").to(self.device)
            output_tensor = self.model(**input_tensor)[0][:, 0, :]
            output_numpy = output_tensor.cpu().detach().numpy()
            # L2 Normalize the query embedding
            output_numpy_normalized = normalize(output_numpy, axis=1, norm='l2')
        return output_numpy_normalized

    def find_nearest_neighbors(self, query: str, k: int = 5):
        """
            Finds the k nearest neighbors for a given query in the UMLS embeddings.
        """
        print(f'Embedding query: "{query}"')
        query_embs = self.embed_query(query)
        D_cosine, I = self.faiss_index.search(query_embs, k)
        return D_cosine, I



    def extract_ontologies(self, query: str, k: int = 5) -> pd.DataFrame:
        """
            Performs a full search, returning the top k nearest neighbors with their details.
        """
        D, I = self.find_nearest_neighbors(query, k)
        nearest_neighbor_indices = I[0]
        results_df = pd.DataFrame({
            'Index': nearest_neighbor_indices,
            'Name': self.metadata.loc[nearest_neighbor_indices, 'Name'].values,
            'Scale': self.metadata.loc[nearest_neighbor_indices, 'Scale'].values,
            'Description': self.metadata.loc[nearest_neighbor_indices, 'Description'].values,
            'Cosine Similarity': D[0]
        })
        return results_df