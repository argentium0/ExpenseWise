"""Monthly Expense Prediction using Linear Regression.

- Trains a scikit-learn Linear Regression model on historical monthly expenditure data.
- Evaluates model accuracy using Mean Absolute Error (MAE) on both a chronological
  train/test split and the full historical series.
- Forecasts estimated future monthly expenditure for upcoming months.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

from src.chart_theme import (
    MAE_BAND_FILL,
    MIDNIGHT_NAVY,
    ORANGE_HALO,
    SAFETY_ORANGE,
    SLATE_MUTED,
    apply_executive_layout,
)


@dataclass(frozen=True)
class PredictionResult:
    """Outputs of the Linear Regression monthly expenditure predictor."""

    historical_df: pd.DataFrame
    forecast_df: pd.DataFrame
    next_month_label: str
    next_month_prediction: float
    train_mae: float
    test_mae: float | None
    full_mae: float
    r2: float
    intercept: float
    monthly_slope: float
    train_months_count: int
    test_months_count: int


def train_and_predict_expenditure(
    monthly_df: pd.DataFrame,
    forecast_months: int = 3,
    test_ratio: float = 0.2,
) -> PredictionResult:
    """Train Linear Regression on monthly expenditure records, evaluate MAE, and forecast."""
    if len(monthly_df) < 3:
        raise ValueError(
            "At least 3 months of historical expense data are required to train the Linear Regression model."
        )
    if forecast_months < 1:
        raise ValueError("forecast_months must be at least 1.")

    ordered = monthly_df.sort_values("month_start").reset_index(drop=True).copy()
    ordered["month_index"] = np.arange(1, len(ordered) + 1)

    X_all = ordered[["month_index"]].to_numpy(dtype=float)
    y_all = ordered["total_expense"].to_numpy(dtype=float)

    # 1. Chronological Train / Test split evaluation for honest out-of-sample MAE
    n_total = len(ordered)
    if n_total >= 5:
        n_test = max(2, int(round(n_total * test_ratio)))
        n_train = n_total - n_test
        X_train, X_test = X_all[:n_train], X_all[n_train:]
        y_train, y_test = y_all[:n_train], y_all[n_train:]

        eval_model = LinearRegression()
        eval_model.fit(X_train, y_train)
        train_mae = float(mean_absolute_error(y_train, eval_model.predict(X_train)))
        test_mae: float | None = float(mean_absolute_error(y_test, eval_model.predict(X_test)))
        split_labels = ["Train"] * n_train + ["Test"] * n_test
    else:
        n_train = n_total
        n_test = 0
        eval_model = LinearRegression()
        eval_model.fit(X_all, y_all)
        train_mae = float(mean_absolute_error(y_all, eval_model.predict(X_all)))
        test_mae = None
        split_labels = ["Train"] * n_total

    # 2. Refit final Linear Regression model on all historical months for future forecasting
    final_model = LinearRegression()
    final_model.fit(X_all, y_all)
    fitted_all = np.maximum(0.0, final_model.predict(X_all))

    full_mae = float(mean_absolute_error(y_all, fitted_all))
    r2 = float(r2_score(y_all, fitted_all))
    intercept = float(final_model.intercept_)
    slope = float(final_model.coef_[0])

    ordered["predicted_expense"] = fitted_all
    ordered["absolute_error"] = np.abs(ordered["total_expense"] - ordered["predicted_expense"])
    ordered["split"] = split_labels

    # 3. Generate future monthly forecasts
    last_month_start = pd.Timestamp(ordered["month_start"].iloc[-1])
    last_index = int(ordered["month_index"].iloc[-1])

    future_dates = [last_month_start + pd.DateOffset(months=i) for i in range(1, forecast_months + 1)]
    future_indices = np.arange(last_index + 1, last_index + forecast_months + 1, dtype=float).reshape(-1, 1)
    future_preds = np.maximum(0.0, final_model.predict(future_indices))

    band_mae = test_mae if test_mae is not None else full_mae
    forecast_df = pd.DataFrame(
        {
            "year_month": [d.strftime("%Y-%m") for d in future_dates],
            "month_start": future_dates,
            "month_index": future_indices.ravel().astype(int),
            "predicted_expense": future_preds,
            "lower_bound": np.maximum(0.0, future_preds - band_mae),
            "upper_bound": future_preds + band_mae,
        }
    )

    return PredictionResult(
        historical_df=ordered,
        forecast_df=forecast_df,
        next_month_label=str(forecast_df["year_month"].iloc[0]),
        next_month_prediction=float(forecast_df["predicted_expense"].iloc[0]),
        train_mae=train_mae,
        test_mae=test_mae,
        full_mae=full_mae,
        r2=r2,
        intercept=intercept,
        monthly_slope=slope,
        train_months_count=n_train,
        test_months_count=n_test,
    )


def plot_expenditure_forecast(result: PredictionResult) -> go.Figure:
    """Interactive 5-Star Plotly Forecast Chart:
    - Actual Monthly Expenditure: Midnight Navy (#020930, width 2.5) with subtle markers
    - Linear Regression Trend: Dashed Slate-Navy (#5A627A)
    - Predicted Future Expenditure: Bold Safety Orange (#FF5A1F, width 3) with glowing markers
    - ± MAE Error Band: Soft translucent Safety Orange (rgba(255, 90, 31, 0.14))
    - Train / Test Split: Clean vertical dotted line with subtle top annotation badge
    - Top horizontal legend (y=1.12) + y-axis top padding preventing overlap
    """
    hist = result.historical_df
    fcast = result.forecast_df

    fig = go.Figure()

    # 1. ± MAE Error Band polygon (anchored smoothly from final fitted point)
    band_x = [str(hist["year_month"].iloc[-1])] + fcast["year_month"].astype(str).tolist()
    last_fit = float(hist["predicted_expense"].iloc[-1])
    band_upper = [last_fit] + fcast["upper_bound"].astype(float).tolist()
    band_lower = [last_fit] + fcast["lower_bound"].astype(float).tolist()

    fig.add_trace(
        go.Scatter(
            x=band_x + band_x[::-1],
            y=band_upper + band_lower[::-1],
            fill="toself",
            fillcolor=MAE_BAND_FILL,
            line={"color": "rgba(255, 90, 31, 0)"},
            hoverinfo="skip",
            name="± MAE Error Band",
            showlegend=True,
        )
    )

    # 2. Actual Monthly Expenditure — Crisp Midnight Navy (#020930, width 2.5)
    fig.add_trace(
        go.Scatter(
            x=hist["year_month"],
            y=hist["total_expense"],
            mode="lines+markers",
            name="Actual Monthly Expenditure",
            line={"color": MIDNIGHT_NAVY, "width": 2.5},
            marker={
                "size": 6.5,
                "color": MIDNIGHT_NAVY,
                "line": {"width": 1.6, "color": "#FFFFFF"},
            },
            customdata=hist["split"],
            hovertemplate="Actual (%{customdata}): <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )

    # 3. Linear Regression Trend — Dashed Slate-Navy (#5A627A)
    fig.add_trace(
        go.Scatter(
            x=hist["year_month"],
            y=hist["predicted_expense"],
            mode="lines",
            name="Linear Regression Trend",
            line={"color": SLATE_MUTED, "width": 2.0, "dash": "dash"},
            hovertemplate="Regression Fit: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )

    # 4. Outer glow halo for future forecasted points (hidden from legend/tooltip)
    fig.add_trace(
        go.Scatter(
            x=fcast["year_month"],
            y=fcast["predicted_expense"],
            mode="markers",
            marker={"size": 16, "color": ORANGE_HALO, "line": {"width": 0}},
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # 5. Predicted Future Expenditure — Bold Safety Orange (#FF5A1F, width 3.0)
    connect_x = [str(hist["year_month"].iloc[-1])] + fcast["year_month"].astype(str).tolist()
    connect_y = [last_fit] + fcast["predicted_expense"].astype(float).tolist()
    marker_sizes = [0] + [8.5] * len(fcast)

    fig.add_trace(
        go.Scatter(
            x=connect_x,
            y=connect_y,
            mode="lines+markers",
            name="Predicted Future Expenditure",
            line={"color": SAFETY_ORANGE, "width": 3.0},
            marker={
                "size": marker_sizes,
                "color": SAFETY_ORANGE,
                "symbol": "diamond",
                "line": {"width": 1.8, "color": "#FFFFFF"},
            },
            hovertemplate="Forecast: <b>Rs. %{y:,.0f}</b><extra></extra>",
        )
    )

    y_max = float(
        max(
            hist["total_expense"].max(),
            hist["predicted_expense"].max(),
            fcast["upper_bound"].max(),
        )
    )
    apply_executive_layout(fig, height=405, y_max=y_max)

    # 6. Train / Test Split vertical dotted line + subtle top annotation badge
    if result.test_months_count > 0 and 0 < result.train_months_count < len(hist):
        split_x_label = str(hist["year_month"].iloc[result.train_months_count])
        fig.add_vline(
            x=split_x_label,
            line_width=1.4,
            line_dash="dot",
            line_color="rgba(90, 98, 122, 0.55)",
        )
        fig.add_annotation(
            x=split_x_label,
            y=0.92,
            xref="x",
            yref="paper",
            text="HOLD-OUT TEST SPLIT",
            showarrow=False,
            yanchor="top",
            font={
                "family": "JetBrains Mono, monospace",
                "size": 9.5,
                "color": MIDNIGHT_NAVY,
            },
            bgcolor="#F2F2F2",
            bordercolor="rgba(2, 9, 48, 0.14)",
            borderwidth=1,
            borderpad=4,
        )

    return fig
