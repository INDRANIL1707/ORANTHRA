import pytest
pytest.importorskip("torch")

from training.iipe.train import classification_metrics


def test_classification_metrics_report_fixed_vocabulary_confusion_and_supported_macro():
    report = classification_metrics(
        y_true=[0, 0, 1, 1],
        y_pred=[0, 1, 1, 1],
        class_count=3,
    )
    assert report["label_count"] == 4
    assert report["accuracy"] == pytest.approx(0.75)
    assert report["macro_precision_supported_classes"] == pytest.approx((1.0 + 2/3) / 2)
    assert report["macro_recall_supported_classes"] == pytest.approx((0.5 + 1.0) / 2)
    assert report["macro_f1_supported_classes"] == pytest.approx((2/3 + 0.8) / 2)
    assert report["supported_class_ids"] == [0, 1]
    assert report["confusion_matrix"] == [
        [1, 1, 0],
        [0, 2, 0],
        [0, 0, 0],
    ]
    assert report["per_class"][2]["support"] == 0
    assert report["per_class"][2]["f1"] is None


def test_classification_metrics_empty_partition_is_explicit_not_nan():
    report = classification_metrics([], [], class_count=2)
    assert report["label_count"] == 0
    assert report["accuracy"] is None
    assert report["macro_f1_supported_classes"] is None
    assert report["confusion_matrix"] == [[0, 0], [0, 0]]


def test_classification_metrics_reject_out_of_vocabulary_predictions():
    with pytest.raises(ValueError, match="outside fixed vocabulary"):
        classification_metrics([0], [2], class_count=2)
