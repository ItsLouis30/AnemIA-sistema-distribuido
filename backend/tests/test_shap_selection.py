"""SHAP debe explicar la clase predicha, no siempre la clase cero."""
import numpy as np
import pytest

from explainability.shap_explainer import _predicted_class_weights


@pytest.mark.parametrize("pred_idx", range(4))
def test_multiclass_array_selects_predicted_class(pred_idx):
    values = np.arange(12).reshape(1, 3, 4)
    np.testing.assert_array_equal(
        _predicted_class_weights(values, pred_idx), values[0, :, pred_idx]
    )


@pytest.mark.parametrize("pred_idx", range(4))
def test_multiclass_list_selects_predicted_class(pred_idx):
    values = [np.full((1, 3), idx) for idx in range(4)]
    np.testing.assert_array_equal(
        _predicted_class_weights(values, pred_idx), values[pred_idx][0]
    )
