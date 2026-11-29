"""Download the IBM sample employee attrition dataset used by this project."""

from pathlib import Path
from urllib.request import urlretrieve


DATA_URL = (
    "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/"
    "data/emp_attrition.csv"
)
DESTINATION = Path(__file__).parent / "data" / "employee_attrition.csv"


def main():
    DESTINATION.parent.mkdir(exist_ok=True)
    urlretrieve(DATA_URL, DESTINATION)
    print(f"Downloaded dataset to {DESTINATION}")


if __name__ == "__main__":
    main()
