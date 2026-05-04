import numpy as np  # type: ignore
from sklearn.linear_model import LinearRegression  # type: ignore


def predict_temperature_trend(past_temps):
    """
    Predict the next day's temperature based on past temperature values
    using a simple linear regression model.

    Parameters
    ----------
    past_temps : list or array-like
        A sequence of past daily temperature values (e.g., [30, 32, 31, 33, 34]).

    Returns
    -------
    float
        Predicted temperature for the next day, rounded to 2 decimal places.
        Returns None if input is invalid or empty.
    """

    # Validate input
    if not past_temps or len(past_temps) < 2:
        # Need at least 2 points to fit a regression line
        return None

    try:
        # Prepare data for regression
        X = np.arange(len(past_temps)).reshape(-1, 1)
        y = np.array(past_temps, dtype=float)

        # Fit linear regression model
        model = LinearRegression()
        model.fit(X, y)

        # Predict next day's temperature
        next_day = np.array([[len(past_temps)]])
        prediction = model.predict(next_day)

        return round(float(prediction[0]), 2)

    except Exception as e:
        # Log error for debugging
        print(f"Prediction error: {e}")
        return None
