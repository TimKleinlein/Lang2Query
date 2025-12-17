import ast
import json
import os
from typing import Union, IO, Optional

import numpy as np
import pandas as pd
import polars as pl
import torch
from sklearn.preprocessing import normalize
from transformers import AutoTokenizer, AutoModel
import tqdm

# Your FAISS helper as you wired it
from .faiss import FaissUMLS


def _parse_scale(scale_str: Optional[str]) -> dict:
    """
    Parse a stringified dict like:
      "{'unit': 'tablet/day', 'allowed_values': None}"
    -> {'unit': <str|None>, 'allowed_values': <list[str]|None>}
    """
    if scale_str is None or (isinstance(scale_str, float) and pd.isna(scale_str)):
        return {"unit": None, "allowed_values": None}
    try:
        d = ast.literal_eval(str(scale_str))
        unit = d.get("unit", None)
        allowed_values = d.get("allowed_values", None)
        if allowed_values is not None:
            allowed_values = [str(x) for x in allowed_values]
        return {
            "unit": None if unit is None else str(unit),
            "allowed_values": allowed_values,
        }
    except Exception:
        return {"unit": None, "allowed_values": None}


def _read_csv_with_optional_description(
    csv_source: Union[str, os.PathLike, IO[bytes], IO[str]]
) -> pd.DataFrame:
    """
    Read a CSV that ALWAYS has Name and Scale, and MAY have Description.
    - Required headers: Name, Scale
    - Optional header: Description
    Returns a DataFrame with columns ['Name','Scale','Description'] (Description may be missing -> filled with None).
    Header matching is case-insensitive and whitespace-insensitive.
    """
    df = pd.read_csv(csv_source, dtype=str)
    # Normalize column names (case/space-insensitive)
    cols_lc = {str(c).lower().strip(): c for c in df.columns}
    required = {"name", "scale"}
    if not required.issubset(set(cols_lc.keys())):
        raise ValueError(
            "CSV must contain at least the columns 'Name' and 'Scale'. "
            f"Got columns: {list(df.columns)}"
        )

    # Build rename map for required and optional columns
    rename_map = {}
    for key, proper in [("name", "Name"), ("scale", "Scale"), ("description", "Description")]:
        if key in cols_lc:
            rename_map[cols_lc[key]] = proper

    df = df.rename(columns=rename_map)

    # Ensure required columns exist, add Description if missing
    if "Description" not in df.columns:
        df["Description"] = None

    # Coerce to str dtype for Name/Scale; Description stays None if missing
    df["Name"] = df["Name"].astype(str)
    df["Scale"] = df["Scale"].astype(str)
    df["Description"] = df["Description"].where(df["Description"].notna(), None)

    return df[["Name", "Scale", "Description"]]



def generate_embeddings(
    input_csv: Union[str, os.PathLike, IO[bytes], IO[str]],
    model_path: str,
    out_parquet_path: str,
    out_faiss_index_path: str,
    out_metadata_csv_path: str,
    embed_cls_index: int = 0,
) -> dict:
    """
    Read (Name, Scale, [Description]) CSV, embed Name with SapBERT, store Parquet (Name, Text_Embs, Scale, Description),
    then create FAISS index and a metadata CSV that includes Name, Description, and Scale.
    """
    # ---------- Load input ----------
    df_in = _read_csv_with_optional_description(input_csv)
    df_in["Scale"] = df_in["Scale"].apply(_parse_scale)

    # ---------- Load embedding model ----------
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = AutoModel.from_pretrained(model_path).to(device)
    model.eval()

    # ---------- Embed names ----------
    rows = []
    with torch.no_grad():
        for _, row in tqdm.tqdm(df_in.iterrows(), total=len(df_in), desc="Embedding rows"):
            name = str(row["Name"])
            inputs = tokenizer(
                name,
                return_tensors="pt",
                truncation=True,
                max_length=64
            ).to(device)

            # last_hidden_state: [batch, seq_len, hidden]
            last_hidden = model(**inputs)[0]
            cls_vec = last_hidden[:, embed_cls_index, :]          # (1, hidden)
            vec_np = cls_vec.detach().cpu().numpy()               # (1, hidden)
            vec_np = normalize(vec_np, axis=1, norm="l2")         # (1, hidden)
            emb_1d = vec_np.squeeze(0).astype(np.float32)         # (hidden,)

            rows.append({
                "Name": name,
                "Text_Embs": emb_1d.tolist(),
                "Scale": row["Scale"],
                "Description": row["Description"] if pd.notna(row["Description"]) else None,
            })

    # ---------- Build Polars DataFrame with explicit schema ----------
    text_embs_series = pl.Series(
        "Text_Embs",
        [r["Text_Embs"] for r in rows],
        dtype=pl.List(pl.Float32),
    )
    scale_series = pl.Series(
        "Scale",
        [r["Scale"] for r in rows],
        dtype=pl.Struct([
            pl.Field("unit", pl.Utf8),
            pl.Field("allowed_values", pl.List(pl.Utf8)),
        ]),
    )
    desc_series = pl.Series(
        "Description",
        [r["Description"] for r in rows],
        dtype=pl.Utf8,  # Utf8 allows nulls in Polars
    )

    df_out = pl.DataFrame({
        "Name": [r["Name"] for r in rows],
        "Text_Embs": text_embs_series,
        "Scale": scale_series,
        "Description": desc_series,
    })

    # ---------- Write Parquet ----------
    os.makedirs(os.path.dirname(out_parquet_path), exist_ok=True)
    df_out.write_parquet(out_parquet_path, compression="zstd")

    # ---------- Build FAISS index ----------
    os.makedirs(os.path.dirname(out_faiss_index_path), exist_ok=True)
    indexed = FaissUMLS(model_path=model_path, embeddings_path=out_parquet_path)
    indexed._store_faiss_index(out_faiss_index_path)

    # ---------- Write Metadata CSV that includes Description ----------
    # Keep metadata simple and self-contained. Serialize Scale as JSON.
    os.makedirs(os.path.dirname(out_metadata_csv_path), exist_ok=True)
    meta_pd = pd.DataFrame({
        "Name": [r["Name"] for r in rows],
        "Description": [r["Description"] for r in rows],
        "Scale": [repr({"unit": r["Scale"]["unit"],
                    "allowed_values": r["Scale"]["allowed_values"]})
              for r in rows],
    })
    meta_pd.to_csv(out_metadata_csv_path, index=False)

    # for frontend ontology list
    items = [
        {
            "name": r["Name"],
            "scale": {
                "unit": r["Scale"]["unit"],
                "allowed_values": r["Scale"]["allowed_values"],
            },
            # include if useful in the future:
            "description": r["Description"],
        }
        for r in rows
    ]

    return {
        "num_rows": len(df_in),
        "device": str(device),
        "parquet": out_parquet_path,
        "faiss_index": out_faiss_index_path,
        "metadata_csv": out_metadata_csv_path,
        "items": items,
    }
