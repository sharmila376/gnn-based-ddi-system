import os
import time
import json
import glob
import requests
import pandas as pd
import torch
from torch_geometric.data import Data

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
BIOSNAP_PATH = os.path.join(DATA_DIR, "ChCh-Miner_durgbank-chem-chem.tsv")
SMILES_CACHE_PATH = os.path.join(PROCESSED_DIR, "smiles_cache.json")
DRUG_INDEX_PATH = os.path.join(PROCESSED_DIR, "drug_index.json")
GRAPH_PATH = os.path.join(PROCESSED_DIR, "ddi_graph.pt")
DDINTER_GLOB = os.path.join(DATA_DIR, "ddinter_downloads_code_*.csv")

SEVERITY_MAP = {"Minor": 0, "Moderate": 1, "Major": 2}
SEVERITY_LABELS = {0: "Minor", 1: "Moderate", 2: "Major"}


def load_biosnap_pairs(path=BIOSNAP_PATH):
    df = pd.read_csv(path, sep="\t", header=None, names=["drug_a", "drug_b"])
    return df


def fetch_smiles_from_pubchem(drug_id, session=None):
    sess = session or requests
    try:
        url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/substance/sourceid/DrugBank/{drug_id}/JSON"
        r = sess.get(url, timeout=20)
        if r.status_code != 200:
            return None, None
        sub = r.json().get("PC_Substances", [])
        if not sub:
            return None, None
        sub = sub[0]
        name = sub.get("synonyms", [drug_id])[0]
        quoted = requests.utils.quote(name)
        url2 = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{quoted}/property/ConnectivitySMILES/JSON"
        r2 = sess.get(url2, timeout=20)
        if r2.status_code != 200:
            return name, None
        props = r2.json().get("PropertyTable", {}).get("Properties", [])
        smiles = props[0].get("ConnectivitySMILES") if props else None
        return name, smiles
    except Exception as e:
        print(f"  fetch error for {drug_id}: {e}")
        return None, None


def build_smiles_cache(drug_ids, cache_path=SMILES_CACHE_PATH, delay=0.08):
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    cache = {}
    if os.path.exists(cache_path):
        with open(cache_path, "r") as f:
            cache = json.load(f)
        print(f"Loaded {len(cache)} cached SMILES entries")

    session = requests.Session()
    for i, did in enumerate(drug_ids):
        if did in cache and cache[did].get("smiles"):
            continue
        name, smiles = fetch_smiles_from_pubchem(did, session)
        cache[did] = {"name": name or did, "smiles": smiles or ""}
        if (i + 1) % 50 == 0:
            with open(cache_path, "w") as f:
                json.dump(cache, f)
            print(f"  fetched {i+1}/{len(drug_ids)} (have SMILES: {sum(1 for v in cache.values() if v.get('smiles'))})")
        time.sleep(delay)

    with open(cache_path, "w") as f:
        json.dump(cache, f)
    have_smiles = sum(1 for v in cache.values() if v.get("smiles"))
    print(f"Done. {have_smiles}/{len(drug_ids)} drugs have SMILES")
    return cache


def build_drug_index(drug_ids):
    idx = {did: i for i, did in enumerate(sorted(drug_ids))}
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    with open(DRUG_INDEX_PATH, "w") as f:
        json.dump(idx, f)
    return idx


def build_ddi_graph(df, drug_idx, smiles_cache):
    edges = []
    for _, row in df.iterrows():
        a, b = row["drug_a"], row["drug_b"]
        if a in drug_idx and b in drug_idx:
            edges.append([drug_idx[a], drug_idx[b]])
    if not edges:
        raise RuntimeError("No edges could be built")
    edge_index = torch.tensor(edges, dtype=torch.long).t().contiguous()
    num_nodes = len(drug_idx)
    smiles_list = [smiles_cache.get(did, {}).get("smiles", "") for did in sorted(drug_idx, key=drug_idx.get)]
    names_list = [smiles_cache.get(did, {}).get("name", did) for did in sorted(drug_idx, key=drug_idx.get)]
    data = Data(
        edge_index=edge_index,
        num_nodes=num_nodes,
        smiles=smiles_list,
        names=names_list,
    )
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    torch.save(data, GRAPH_PATH)
    print(f"Saved graph: {num_nodes} nodes, {edge_index.size(1)} edges to {GRAPH_PATH}")
    return data


def load_ddinter_pairs(glob_pattern=DDINTER_GLOB):
    files = sorted(glob.glob(glob_pattern))
    if not files:
        raise FileNotFoundError(f"No DDInter CSV files found matching {glob_pattern}")
    dfs = [pd.read_csv(f) for f in files]
    df = pd.concat(dfs, ignore_index=True)
    df = df[df["Level"].isin(SEVERITY_MAP.keys())].copy()
    df["severity"] = df["Level"].map(SEVERITY_MAP)
    return df[["Drug_A", "Drug_B", "severity"]]


def build_name_to_drugbank_map(smiles_cache):
    name_map = {}
    for did, info in smiles_cache.items():
        name = (info.get("name") or "").strip().lower()
        if name:
            name_map.setdefault(name, []).append(did)
    return name_map


def build_ddi_graph_with_severity(ddinter_df, drug_idx, smiles_cache):
    name_map = build_name_to_drugbank_map(smiles_cache)
    edges = []
    edge_types = []
    seen = set()
    for _, row in ddinter_df.iterrows():
        name_a = str(row["Drug_A"]).strip().lower()
        name_b = str(row["Drug_B"]).strip().lower()
        severity = int(row["severity"])
        ids_a = name_map.get(name_a)
        ids_b = name_map.get(name_b)
        if not ids_a or not ids_b:
            continue
        for da in ids_a:
            for db in ids_b:
                if da not in drug_idx or db not in drug_idx:
                    continue
                if da == db:
                    continue
                key = tuple(sorted((da, db)))
                if key in seen:
                    continue
                seen.add(key)
                edges.append([drug_idx[da], drug_idx[db]])
                edge_types.append(severity)
    if not edges:
        raise RuntimeError("No severity-labeled edges could be built from DDInter")
    edge_index = torch.tensor(edges, dtype=torch.long).t().contiguous()
    edge_type = torch.tensor(edge_types, dtype=torch.long)
    num_nodes = len(drug_idx)
    smiles_list = [smiles_cache.get(did, {}).get("smiles", "") for did in sorted(drug_idx, key=drug_idx.get)]
    names_list = [smiles_cache.get(did, {}).get("name", did) for did in sorted(drug_idx, key=drug_idx.get)]
    data = Data(
        edge_index=edge_index,
        edge_type=edge_type,
        num_nodes=num_nodes,
        smiles=smiles_list,
        names=names_list,
    )
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    torch.save(data, GRAPH_PATH)
    from collections import Counter
    counts = Counter(edge_types)
    print(f"Saved graph: {num_nodes} nodes, {edge_index.size(1)} severity-labeled edges")
    print(f"  Severity distribution: Minor={counts[0]}, Moderate={counts[1]}, Major={counts[2]}")
    print(f"  Saved to {GRAPH_PATH}")
    return data


if __name__ == "__main__":
    print("Loading BIOSNAP pairs...")
    df = load_biosnap_pairs()
    drug_ids = sorted(set(df["drug_a"].unique()) | set(df["drug_b"].unique()))
    print(f"Found {len(drug_ids)} unique drugs, {len(df)} pairs")

    print("Fetching SMILES from PubChem (with caching)...")
    smiles_cache = build_smiles_cache(drug_ids)

    print("Building drug index...")
    drug_idx = build_drug_index(drug_ids)

    print("Loading DDInter severity pairs...")
    ddinter_df = load_ddinter_pairs()
    print(f"Loaded {len(ddinter_df)} DDInter pairs with severity labels")

    print("Building DDI graph with severity edge types...")
    graph = build_ddi_graph_with_severity(ddinter_df, drug_idx, smiles_cache)
    print("Data pipeline complete.")
