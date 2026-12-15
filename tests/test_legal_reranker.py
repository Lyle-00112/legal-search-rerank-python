import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from legal_reranker import MatterRecord, choose_workflow


def test_signed_document_query_selects_delivery_workflow():
    matters = [
        MatterRecord("a", "matter-intake", "new client matter intake conflict check"),
        MatterRecord("b", "signed-document-delivery", "send the signed engagement letter and delivery confirmation"),
        MatterRecord("c", "deadline-follow-up", "limitation period deadline reminder"),
    ]

    assert choose_workflow("send the signed engagement letter", matters) == "signed-document-delivery"
