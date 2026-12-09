"""Per-URL / global feature attributions. TreeSHAP via `shap`; native XGBoost contribs as fallback;
coef*scaled-value for Logistic Regression."""
import numpy as np
import pandas as pd


class Explainer:
    def __init__(self, model, name, columns):
        self.model, self.name, self.columns, self.mode = model, name, list(columns), "none"
        try:
            if name == "Logistic Regression":
                self.scaler = model.named_steps["standardscaler"]
                self.clf = model.named_steps["logisticregression"]
                self.mode = "linear"
            else:
                import shap
                self.ex = shap.TreeExplainer(model)
                self._shap(pd.DataFrame([[0.0] * len(self.columns)], columns=self.columns))
                self.mode = "treeshap"
        except Exception:
            if name == "XGBoost":
                self.mode = "xgb_native"

    def _shap(self, df):
        sv = self.ex.shap_values(df)
        if isinstance(sv, list):
            sv = sv[1]
        sv = np.asarray(sv)
        return sv[:, :, 1] if sv.ndim == 3 else sv

    def contributions(self, df: pd.DataFrame) -> np.ndarray:
        if self.mode == "treeshap":
            return self._shap(df)
        if self.mode == "xgb_native":
            import xgboost as xgb
            return self.model.get_booster().predict(xgb.DMatrix(df), pred_contribs=True)[:, :-1]
        if self.mode == "linear":
            return self.scaler.transform(df) * self.clf.coef_[0]
        return np.zeros(df.shape)

    def explain(self, df: pd.DataFrame, top_k=6):
        c = self.contributions(df)[0]
        order = np.argsort(-np.abs(c))[:top_k]
        return [{"feature": self.columns[i], "value": float(df.iloc[0, i]),
                 "impact": round(float(c[i]), 4),
                 "direction": "phishing" if c[i] > 0 else "legitimate"} for i in order]
