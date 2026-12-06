
import pandas as pd
from pathlib import Path
from abc import ABC, abstractmethod


# Common interface for different wait-time data sources
class IWaitDataSource(ABC):

    @abstractmethod
    def get_observations(self, establishment_id):
        pass


class AbstractWaitSource(IWaitDataSource):
    pass


# Historical observations from our CSV dataset
class ManualObservationSource(AbstractWaitSource):

    def __init__(self):

        root = Path(__file__).resolve().parents[2]

        self.observations = pd.read_csv(
            root / "data" / "manual_wait_observations.csv"
        )

        self.observations["observedAt"] = pd.to_datetime(
            self.observations["observedAt"]
        )

        # Extract useful time attributes
        self.observations["weekday"] = (
            self.observations["observedAt"].dt.weekday
        )

        self.observations["timeSlot"] = (
            self.observations["observedAt"].dt.hour * 2
            + self.observations["observedAt"].dt.minute // 30
        )

        self.observations["isWeekend"] = (
            self.observations["weekday"] >= 5
        )

    def get_observations(self, establishment_id):

        return self.observations[
            self.observations["establishmentID"]
            == establishment_id
        ].copy()
