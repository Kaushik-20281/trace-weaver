from __future__ import annotations

from traceweaver.domain.models import AtomicClaim, EvidenceDoc, RetrievedPassage


class EvidenceGraphReasoner:
    """Constructs a claim-evidence bipartite graph and computes Personalized PageRank authority."""

    def compute_authority(
        self,
        claims: list[AtomicClaim],
        docs: list[EvidenceDoc],
        passages_by_claim: dict[str, list[RetrievedPassage]],
    ) -> tuple[dict[str, float], list[dict[str, object]], list[dict[str, object]]]:
        node_ids: list[str] = [c.claim_id for c in claims] + [d.doc_id for d in docs]
        if not node_ids:
            return {}, [], []

        adj: dict[str, list[tuple[str, float]]] = {nid: [] for nid in node_ids}
        edges_out: list[dict[str, object]] = []

        for claim in claims:
            for p in passages_by_claim.get(claim.claim_id, []):
                weight = max(0.05, p.lexical_overlap)
                adj[p.doc_id].append((claim.claim_id, weight))
                adj[claim.claim_id].append((p.doc_id, weight * 0.5))
                edges_out.append(
                    {
                        "source": p.doc_id,
                        "target": claim.claim_id,
                        "weight": round(weight, 3),
                    }
                )

        total_trust = sum(max(0.01, d.trust_weight) for d in docs) or 1.0
        seed: dict[str, float] = {nid: 0.0 for nid in node_ids}
        for d in docs:
            seed[d.doc_id] = max(0.01, d.trust_weight) / total_trust

        ranks: dict[str, float] = dict(seed)
        damping = 0.85
        for _ in range(20):
            next_ranks: dict[str, float] = {
                nid: (1.0 - damping) * seed[nid] for nid in node_ids
            }
            for src, neighbors in adj.items():
                if not neighbors:
                    continue
                total_w = sum(w for _, w in neighbors)
                for dst, w in neighbors:
                    next_ranks[dst] += damping * ranks[src] * (w / total_w)
            ranks = next_ranks

        max_claim_rank = max((ranks[c.claim_id] for c in claims), default=1.0) or 1.0
        authorities = {
            c.claim_id: round(min(1.0, ranks[c.claim_id] / max_claim_rank), 4)
            for c in claims
        }
        nodes_out: list[dict[str, object]] = []
        for c in claims:
            nodes_out.append({"id": c.claim_id, "kind": "claim", "label": c.text[:48]})
        for d in docs:
            nodes_out.append({"id": d.doc_id, "kind": "evidence", "label": d.title[:48]})

        return authorities, nodes_out, edges_out
