
from datetime import datetime
from models.services.wait_data_source import (
    IWaitDataSource,
    ManualObservationSource
)


class WaitTimeEstimator:

    def __init__(self, data_source: IWaitDataSource):
        self.data_source = data_source

    def estimate_wait(self, establishment_id, target_time):

        observations = self.data_source.get_observations(
            establishment_id
        )

        # No historical data available
        if observations.empty:
            return None

        weekday = target_time.weekday()

        time_slot = (
            target_time.hour * 2
            + target_time.minute // 30
        )

        is_weekend = weekday >= 5

        # First preference: same weekday and time slot
        matching = observations[
            (observations["weekday"] == weekday)
            & (observations["timeSlot"] == time_slot)
        ]

        # Fallback: same time slot and weekday/weekend type
        if len(matching) < 3:

            matching = observations[
                (observations["isWeekend"] == is_weekend)
                & (observations["timeSlot"] == time_slot)
            ]

        # Fallback: nearby time slots
        if len(matching) < 3:

            matching = observations[
                (observations["isWeekend"] == is_weekend)
                & (
                    abs(observations["timeSlot"] - time_slot)
                    <= 1
                )
            ]

        # Not enough relevant observations
        if len(matching) < 3:
            return None

        estimated_wait = matching["rawWaitTime"].mean()

        return round(float(estimated_wait), 2)


# Test the estimator independently
if __name__ == "__main__":

    source = ManualObservationSource()
    estimator = WaitTimeEstimator(source)

    test_time = datetime(2026, 12, 7, 12, 30)

    for establishment_id in ["E001", "E024", "E025", "E026"]:

        wait = estimator.estimate_wait(
            establishment_id,
            test_time
        )

        print(f"{establishment_id}: {wait} minutes")
