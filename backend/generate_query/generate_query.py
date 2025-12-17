from generate_query.extract_keyphrases import LLMExtractor
from generate_query.extract_ontologies import SearchEngine
from generate_query.abbreviation_solver import SynonymAbbreviationPreprocessor
from generate_query.reranker import Reranker
from generate_query.create_query import QueryGenerator

import json, re
from pathlib import Path
import time
import warnings

def generate_query(question, keyword_extraction_model='thewindmom/llama3-med42-8b:latest', query_generation_model='gpt-oss:120b'):

    def safe_name(s: str) -> str:
        # keep it filesystem-safe
        return re.sub(r'[^A-Za-z0-9_.-]+', '_', s)
    
    try:
        extractor = LLMExtractor(keyword_extraction_model) 
        keywords = extractor.extract_keywords(question)
        if not keywords:  # LLM answer with keywords could not be parsed
            warnings.warn('No Key phrases have been extracted.')
            return            

        extractor = SynonymAbbreviationPreprocessor(keyword_extraction_model) 
        extended_keywords = []
        for kw in keywords:
            extended_keyword = extractor.extract_synonyms_detect_abbreviations(kw)
            if extended_keyword:  # it returns None if the LLM parsing failed since it did not return proper Python list
                extended_keywords += extended_keyword
        keywords += extended_keywords

        
        MODEL_PATH = "var/models/sapbert_model"
        FAISS_INDEX_PATH = "var/embeddings/faiss.index"
        METADATA_PATH = "var/embeddings/metadata.csv"
        extractor = SearchEngine(MODEL_PATH, FAISS_INDEX_PATH, METADATA_PATH)

        ontologies = {}
        for kw in keywords:
            df = extractor.extract_ontologies(kw, 5)
            ontologies[kw] = [[df['Name'].values[i], df['Scale'].values[i], df['Description'].values[i]] for i in df.index]

        #reranker = Reranker(model_name="Qwen/Qwen3-Reranker-8B")
        reranker = Reranker()
        for kw in ontologies.keys():
            for ind, ont in enumerate(ontologies[kw]):
                score = reranker.rerank_pair(key_phrase=kw, concept_name=ont[0], concept_description=ont[2])
                ontologies[kw][ind] = ontologies[kw][ind] + [float(score)]  # ensure JSON serializable

        threshold = 0.3
        filtered_ontologies_threshold = {
            key: [t for t in tuples if len(t) >= 4 and isinstance(t[3], (int, float)) and t[3] > threshold]
            for key, tuples in ontologies.items()
        }

        ontologies = filtered_ontologies_threshold
        ontologies_list = []
        for kp, entries in ontologies.items():
            for o in entries:
                ontologies_list.append([o[0], o[2], eval(o[1])])
        
        seen = set()
        unique = []
        for row in ontologies_list:
            if row[0] not in seen:  
                seen.add(row[0])
                unique.append(row)
        ontologies_list = unique


        print(ontologies_list)
        generator = QueryGenerator(query_generation_model)
        query = generator.generate_query(
                    question=question,
                    proposed_ontologies=ontologies_list,
                    input_descriptions=True
                )
        
        print(query)
        return query
    
    except Exception as e:
        print(e)
        return None
