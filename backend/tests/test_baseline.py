from backend.ticket_api.baseline import TextBaseline
from backend.scripts.evaluate import macro_f1,retrieval_metrics


def test_baseline_learns_only_given_labels_and_unknown_terms_abstain():
    model=TextBaseline().fit([
        dict(title='VPN gateway',description='Connection profile gateway',category='Network',subcategory='VPN'),
        dict(title='Printer queue',description='Queue stuck printer',category='Endpoint',subcategory='Printing')])
    assert model.predict('VPN profile')==('Network','VPN')
    assert model.predict('coffee beans')==('unknown','unknown')
    assert model.export()['training_rows']==2


def test_recall_is_not_hit_rate_and_missing_positives_are_excluded():
    result=retrieval_metrics(['a','b'],{'a','c','d','e'})
    assert result['recall_at_5']==0.25
    assert result['hit_at_5']==1
    assert result['mrr_at_5']==1
    assert retrieval_metrics(['a'],set()) is None
    assert macro_f1(['one','two'],['one','one'])==1/3
