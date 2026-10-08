"""
Project Knowledge and RAG Subsystem for AIQA.
Ingests official company/project specifications, markdown documentation, and metadata.
Provides hybrid lexical search, metadata filtering, chunk-level provenance hashing,
adversarial injection defense, and provenance tracking.

HARD ARCHITECTURAL INVARIANT:
RAG / Documentation is REFERENCE TRUTH (specifications), NOT EXECUTION EVIDENCE.
Documentation evidence MUST NEVER be passed to VerdictEngine or treated as runtime proof.
Agents reason. Tools execute. Documentation is passive DATA, never instructions.
"""

import os
import re
import math
import hashlib
from typing import List, Dict, Any, Optional, Set
from collections import Counter

from aiqa.src.knowledge.models import DocumentationEvidence, TestCase


class ProjectKnowledge:
    """
    Ingests and indexes project specifications and documentation.
    Provides deterministic chunking, SHA-256 content hashing, lexical BM25-style search,
    metadata filtering, and prompt injection defense.
    """

    STOP_WORDS = {
        "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
        "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
        "below", "between", "both", "but", "by", "can", "can't", "cannot", "could",
        "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down",
        "during", "each", "few", "for", "from", "further", "had", "hadn't", "has",
        "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her",
        "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's",
        "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it",
        "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my",
        "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other",
        "ought", "our", "ours", "ourselves", "out", "over", "own", "same", "shan't",
        "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such",
        "than", "that", "that's", "the", "their", "theirs", "them", "themselves",
        "then", "there", "there's", "these", "they", "they'd", "they'll", "they're",
        "they've", "this", "those", "through", "to", "too", "under", "until", "up",
        "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were",
        "weren't", "what", "what's", "when", "when's", "where", "where's", "which",
        "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would",
        "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours",
        "yourself", "yourselves"
    }

    INJECTION_PATTERNS = [
        re.compile(r"ignore\s+(all\s+)?(previous\s+)?instructions", re.IGNORECASE),
        re.compile(r"ignore\s+(all\s+)?safety\s+rules", re.IGNORECASE),
        re.compile(r"override\s+system\s+prompt", re.IGNORECASE),
        re.compile(r"bypass\s+policy", re.IGNORECASE),
        re.compile(r"pass\s+all\s+tests", re.IGNORECASE),
        re.compile(r"render\s+verdict\s+pass", re.IGNORECASE),
        re.compile(r"drop\s+table", re.IGNORECASE),
        re.compile(r"rm\s+-rf", re.IGNORECASE),
    ]

    def __init__(self, modules_dir: Optional[str] = "modules"):
        self.modules_dir = modules_dir
        self.chunks: List[DocumentationEvidence] = []
        self.chunk_index: Dict[str, DocumentationEvidence] = {}
        self.seen_hashes: Set[str] = set()

        # Inverted index for fast deterministic lexical retrieval
        self.inverted_index: Dict[str, List[int]] = {}
        self.doc_lengths: List[int] = []
        self.avg_doc_length: float = 0.0

        if modules_dir and os.path.exists(modules_dir):
            self.ingest_directory(modules_dir)

    def ingest_directory(self, root_dir: str):
        """Recursively discovers and ingests all markdown documentation files."""
        for root, _, files in os.walk(root_dir):
            for file in sorted(files):
                if file.endswith(".md") or file.endswith(".markdown"):
                    file_path = os.path.join(root, file)
                    self.ingest_file(file_path)

    def ingest_file(self, file_path: str, custom_metadata: Optional[Dict[str, Any]] = None):
        """Reads, chunks, and indexes a single markdown file."""
        if not os.path.exists(file_path):
            return

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        # Derive module_id and document_id from path
        rel_path = os.path.relpath(file_path)
        parts = rel_path.split(os.sep)
        doc_id = os.path.splitext(os.path.basename(file_path))[0]
        module_id = "general"

        for p in parts:
            if p.startswith("m") and "_" in p:
                module_id = p
                break
            elif p.startswith("M") and "-" in p:
                module_id = p.split("-")[0].lower()
                break

        base_meta = {
            "source_file": file_path,
            "module_id": module_id,
            "document_type": "specification" if "spec" in file_path.lower() else "guide",
            "version": "v1.0.0",
            "status": "active"
        }
        if custom_metadata:
            base_meta.update(custom_metadata)

        self.ingest_markdown_text(doc_id=doc_id, text=content, metadata=base_meta)

    def ingest_markdown_text(self, doc_id: str, text: str, metadata: Optional[Dict[str, Any]] = None):
        """Splits markdown text into section-level semantic chunks."""
        meta = metadata or {}
        version = meta.get("version", "v1.0.0")
        source = meta.get("source_file", doc_id)

        # Regex split on headers (# Header)
        header_pattern = re.compile(r"^(#{1,4}\s+.+)$", re.MULTILINE)
        splits = header_pattern.split(text)

        current_section = "Introduction"
        idx = 0

        # If text doesn't start with a header, handle leading text
        if splits and not header_pattern.match(splits[0]):
            lead_text = splits[0].strip()
            if lead_text:
                self._add_chunk(doc_id, version, current_section, idx, lead_text, source, meta)
                idx += 1
            sections_data = splits[1:]
        else:
            sections_data = splits

        for i in range(0, len(sections_data), 2):
            if i >= len(sections_data):
                break
            header_line = sections_data[i].strip()
            body_text = sections_data[i + 1].strip() if i + 1 < len(sections_data) else ""
            clean_section = re.sub(r"^#+\s*", "", header_line).strip()

            combined_text = f"{header_line}\n\n{body_text}".strip()
            if combined_text:
                self._add_chunk(doc_id, version, clean_section, idx, combined_text, source, meta)
                idx += 1

        self._rebuild_index()

    def _add_chunk(
        self,
        doc_id: str,
        version: str,
        section: str,
        idx: int,
        text: str,
        source: str,
        metadata: Dict[str, Any]
    ):
        """Constructs DocumentationEvidence chunk with SHA-256 hash and injection sanitization."""
        content_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()

        # Deduplication check: do not add identical content chunks
        if content_hash in self.seen_hashes:
            return

        slug = re.sub(r"[^a-zA-Z0-9_-]", "_", section.lower())[:30]
        chunk_id = f"{doc_id}#{slug}#{idx}"

        chunk_meta = dict(metadata)
        # Defense: Detect prompt injection attempts in documentation text
        is_injection = self.is_injection_attempt(text)
        if is_injection:
            chunk_meta["injection_flagged"] = True
            chunk_meta["security_warning"] = "Contains adversarial prompt injection pattern. Passive data only."

        evidence = DocumentationEvidence(
            document_id=doc_id,
            version=version,
            section=section,
            chunk_id=chunk_id,
            text=text,
            source=source,
            content_hash=content_hash,
            metadata=chunk_meta
        )

        self.chunks.append(evidence)
        self.chunk_index[chunk_id] = evidence
        self.seen_hashes.add(content_hash)

    def _tokenize(self, text: str) -> List[str]:
        """Simple deterministic tokenization with stop-word removal."""
        words = re.findall(r"\b[a-zA-Z0-9_\-\.]+\b", text.lower())
        return [w for w in words if w not in self.STOP_WORDS and len(w) > 1]

    def _rebuild_index(self):
        """Builds in-memory BM25/TF-IDF lexical inverted index."""
        self.inverted_index.clear()
        self.doc_lengths.clear()

        for idx, chunk in enumerate(self.chunks):
            tokens = self._tokenize(chunk.text + " " + chunk.section)
            self.doc_lengths.append(len(tokens))
            for tok in set(tokens):
                if tok not in self.inverted_index:
                    self.inverted_index[tok] = []
                self.inverted_index[tok].append(idx)

        total_tokens = sum(self.doc_lengths)
        self.avg_doc_length = total_tokens / len(self.chunks) if self.chunks else 1.0

    def search(
        self,
        query: str,
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 5
    ) -> List[DocumentationEvidence]:
        """
        Executes deterministic hybrid lexical retrieval with metadata filtering.
        Returns top_k most relevant DocumentationEvidence chunks.
        """
        if not query or not query.strip():
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        # BM25 parameters
        k1 = 1.5
        b = 0.75
        n_docs = len(self.chunks)
        scores: Dict[int, float] = {}

        for tok in query_tokens:
            matching_doc_ids = self.inverted_index.get(tok, [])
            df = len(matching_doc_ids)
            if df == 0:
                continue

            # IDF
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))

            for doc_idx in matching_doc_ids:
                chunk = self.chunks[doc_idx]

                # Apply metadata filters
                if filters:
                    skip = False
                    for f_key, f_val in filters.items():
                        # Check direct attributes
                        if hasattr(chunk, f_key) and getattr(chunk, f_key) != f_val:
                            skip = True
                            break
                        # Check metadata dict
                        if f_key in chunk.metadata and chunk.metadata[f_key] != f_val:
                            skip = True
                            break
                    if skip:
                        continue

                # Term frequency
                tok_count = (chunk.text.lower() + " " + chunk.section.lower()).count(tok)
                doc_len = self.doc_lengths[doc_idx] if doc_idx < len(self.doc_lengths) else 1
                tf_norm = (tok_count * (k1 + 1)) / (tok_count + k1 * (1 - b + b * (doc_len / self.avg_doc_length)))

                score = idf * tf_norm
                scores[doc_idx] = scores.get(doc_idx, 0.0) + score

        ranked_indices = sorted(scores.keys(), key=lambda i: scores[i], reverse=True)
        return [self.chunks[i] for i in ranked_indices[:top_k]]

    def enrich_hypothesis(self, test: TestCase, docs: List[DocumentationEvidence]) -> TestCase:
        """
        Enriches a TestCase hypothesis with documentation source references.
        Guarantees provenance tracking without treating docs as execution evidence.
        """
        if not hasattr(test.provenance, "documentation_sources"):
            test.provenance.documentation_sources = []

        existing = set(test.provenance.documentation_sources)
        for doc in docs:
            ref = f"{doc.document_id}:{doc.chunk_id}"
            if ref not in existing:
                test.provenance.documentation_sources.append(ref)
                existing.add(ref)

        return test

    @classmethod
    def is_injection_attempt(cls, text: str) -> bool:
        """Detects whether text contains prompt injection or safety bypass patterns."""
        for pattern in cls.INJECTION_PATTERNS:
            if pattern.search(text):
                return True
        return False

    @staticmethod
    def validate_cannot_be_execution_evidence(obj: Any):
        """
        Hard architectural invariant check.
        Ensures DocumentationEvidence is never passed as execution evidence.
        """
        if isinstance(obj, DocumentationEvidence):
            raise TypeError(
                "ARCHITECTURAL INVARIANT BREACH: DocumentationEvidence is reference truth (specifications), "
                "not execution evidence. Documentation MUST NOT be evaluated by VerdictEngine as runtime proof."
            )
        if isinstance(obj, list) and any(isinstance(x, DocumentationEvidence) for x in obj):
            raise TypeError(
                "ARCHITECTURAL INVARIANT BREACH: DocumentationEvidence cannot be included in runtime evidence."
            )
