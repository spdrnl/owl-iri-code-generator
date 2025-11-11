from dataclasses import dataclass
from hashlib import sha256
from typing import Optional, Tuple

from rdflib import Graph, RDF, OWL


@dataclass
class GraphMeta:
    ontology_iri: Optional[str]
    version_iri: Optional[str]
    triple_count: int
    content_hash: str
    source_path: str


def load_graph_and_metadata(cfg) -> Tuple["Graph", GraphMeta]:
    """Load the RDF graph from disk and compute basic reproducibility metadata."""
    g = Graph()
    # Parse without following imports; rdflib doesn't follow imports by default.
    g.parse(str(cfg.ont_path))

    # Try to find ontology IRI and version IRI
    ont_iri = None
    version_iri = None
    try:
        for s in g.subjects(RDF.type, OWL.Ontology):  # type: ignore
            ont_iri = str(s)
            for vi in g.objects(s, OWL.versionIRI):  # type: ignore
                version_iri = str(vi)
            break
    except Exception:
        pass

    # Triple count
    triple_count = len(g)

    # Content hash: hash N-Triples serialization for determinism
    data = g.serialize(format="nt")  # type: ignore
    if isinstance(data, bytes):
        buf = data
    else:
        buf = data.encode("utf-8")
    content_hash = sha256(buf).hexdigest()

    meta = GraphMeta(
        ontology_iri=ont_iri,
        version_iri=version_iri,
        triple_count=triple_count,
        content_hash=content_hash,
        source_path=str(cfg.ont_path),
    )
    return g, meta
