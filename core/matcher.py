"""
Face matching module for comparing embeddings.
Supports cosine similarity and Euclidean distance with configurable thresholds.
"""

import numpy as np
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
from enum import Enum
from scipy.spatial.distance import cosine, euclidean


class DistanceMetric(Enum):
    """Supported distance metrics."""
    COSINE = 'cosine'
    EUCLIDEAN = 'euclidean'


@dataclass
class MatchResult:
    """Container for face matching results."""
    is_match: bool
    distance: float
    similarity: float  # 0-1, higher is better
    matched_id: Optional[str] = None
    confidence: float = 0.0  # Match confidence 0-1
    
    def __repr__(self) -> str:
        if self.is_match:
            return f"Match(id={self.matched_id}, similarity={self.similarity:.3f}, confidence={self.confidence:.3f})"
        return f"NoMatch(distance={self.distance:.3f})"


class FaceMatcher:
    """Face matcher for comparing embeddings using various distance metrics."""
    
    def __init__(self, 
                 metric: DistanceMetric = DistanceMetric.COSINE,
                 threshold: float = 0.6):
        """
        Initialize face matcher.
        
        Args:
            metric: Distance metric to use (COSINE or EUCLIDEAN)
            threshold: Matching threshold
                      - For COSINE: similarity threshold (0-1, higher = stricter)
                        Typical: 0.4-0.6 for FaceNet, 0.5-0.7 for ArcFace
                      - For EUCLIDEAN: distance threshold (lower = stricter)
                        Typical: 0.8-1.2 for FaceNet, 0.6-1.0 for ArcFace
        """
        self.metric = metric
        self.threshold = threshold
        
        print(f"[FaceMatcher] Initialized with metric={metric.value}, threshold={threshold}")
    
    def calculate_distance(self, 
                          embedding1: np.ndarray, 
                          embedding2: np.ndarray) -> float:
        """
        Calculate distance between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Distance value
        """
        # Ensure embeddings are 1D
        embedding1 = embedding1.flatten()
        embedding2 = embedding2.flatten()
        
        # Validate shapes
        if embedding1.shape != embedding2.shape:
            raise ValueError(f"Embedding shape mismatch: {embedding1.shape} vs {embedding2.shape}")
        
        if self.metric == DistanceMetric.COSINE:
            # Cosine distance (1 - cosine similarity)
            return float(cosine(embedding1, embedding2))
        elif self.metric == DistanceMetric.EUCLIDEAN:
            # Euclidean (L2) distance
            return float(euclidean(embedding1, embedding2))
        else:
            raise ValueError(f"Unsupported metric: {self.metric}")
    
    def calculate_similarity(self, 
                            embedding1: np.ndarray, 
                            embedding2: np.ndarray) -> float:
        """
        Calculate similarity score (0-1, higher is more similar).
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score (0-1)
        """
        distance = self.calculate_distance(embedding1, embedding2)
        
        if self.metric == DistanceMetric.COSINE:
            # Convert cosine distance to similarity
            return 1.0 - distance
        elif self.metric == DistanceMetric.EUCLIDEAN:
            # Convert Euclidean distance to similarity (inverse)
            # Normalize to 0-1 range (assuming distances typically < 2.0)
            return max(0.0, 1.0 - (distance / 2.0))
        else:
            return 0.0
    
    def match(self, 
             embedding1: np.ndarray, 
             embedding2: np.ndarray,
             person_id: Optional[str] = None) -> MatchResult:
        """
        Match two face embeddings.
        
        Args:
            embedding1: Query embedding
            embedding2: Reference embedding
            person_id: ID of the reference person (optional)
            
        Returns:
            MatchResult object
        """
        distance = self.calculate_distance(embedding1, embedding2)
        similarity = self.calculate_similarity(embedding1, embedding2)
        
        # Determine match based on metric
        if self.metric == DistanceMetric.COSINE:
            is_match = similarity >= self.threshold
            confidence = similarity
        else:  # EUCLIDEAN
            is_match = distance <= self.threshold
            # Convert distance to confidence (inverse relationship)
            confidence = max(0.0, 1.0 - (distance / 2.0))
        
        return MatchResult(
            is_match=is_match,
            distance=distance,
            similarity=similarity,
            matched_id=person_id if is_match else None,
            confidence=confidence
        )
    
    def find_best_match(self,
                       query_embedding: np.ndarray,
                       reference_embeddings: Dict[str, np.ndarray],
                       return_all: bool = False) -> Tuple[Optional[MatchResult], List[MatchResult]]:
        """
        Find best match from a database of embeddings.
        
        Args:
            query_embedding: Embedding to match
            reference_embeddings: Dict of {person_id: embedding}
            return_all: Whether to return all match results
            
        Returns:
            Tuple of (best_match, all_matches)
            - best_match: Best MatchResult or None if no match
            - all_matches: List of all MatchResults (empty if return_all=False)
        """
        if not reference_embeddings:
            return None, []
        
        all_results = []
        
        # Compare with all reference embeddings
        for person_id, ref_embedding in reference_embeddings.items():
            result = self.match(query_embedding, ref_embedding, person_id)
            all_results.append(result)
        
        # Sort by similarity (descending)
        all_results.sort(key=lambda x: x.similarity, reverse=True)
        
        # Get best match if it passes threshold
        best_result = all_results[0]
        best_match = best_result if best_result.is_match else None
        
        return best_match, (all_results if return_all else [])
    
    def batch_match(self,
                   query_embeddings: List[np.ndarray],
                   reference_embeddings: Dict[str, np.ndarray]) -> List[Optional[MatchResult]]:
        """
        Match multiple query embeddings against reference database.
        
        Args:
            query_embeddings: List of embeddings to match
            reference_embeddings: Dict of {person_id: embedding}
            
        Returns:
            List of best MatchResult for each query (None if no match)
        """
        results = []
        
        for query_emb in query_embeddings:
            best_match, _ = self.find_best_match(query_emb, reference_embeddings)
            results.append(best_match)
        
        return results


# Convenience functions
def match_faces(embedding1: np.ndarray,
               embedding2: np.ndarray,
               metric: str = 'cosine',
               threshold: float = 0.6) -> MatchResult:
    """
    Convenience function to match two face embeddings.
    
    Args:
        embedding1: First embedding
        embedding2: Second embedding
        metric: 'cosine' or 'euclidean'
        threshold: Matching threshold
        
    Returns:
        MatchResult object
    """
    metric_enum = DistanceMetric.COSINE if metric.lower() == 'cosine' else DistanceMetric.EUCLIDEAN
    matcher = FaceMatcher(metric=metric_enum, threshold=threshold)
    return matcher.match(embedding1, embedding2)


def find_match(query_embedding: np.ndarray,
              database: Dict[str, np.ndarray],
              metric: str = 'cosine',
              threshold: float = 0.6) -> Optional[MatchResult]:
    """
    Convenience function to find best match in database.
    
    Args:
        query_embedding: Embedding to match
        database: Dict of {person_id: embedding}
        metric: 'cosine' or 'euclidean'
        threshold: Matching threshold
        
    Returns:
        Best MatchResult or None
    """
    metric_enum = DistanceMetric.COSINE if metric.lower() == 'cosine' else DistanceMetric.EUCLIDEAN
    matcher = FaceMatcher(metric=metric_enum, threshold=threshold)
    best_match, _ = matcher.find_best_match(query_embedding, database)
    return best_match