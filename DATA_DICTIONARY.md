# Employee Attrition Dataset: Data Dictionary

Source: IBM synthetic Employee Attrition sample dataset. The dataset contains 1,470 synthetic employee records and 35 columns.

## Target

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `Attrition` | Categorical | Whether the employee left the organization: `Yes` or `No`. | Prediction target; not an input. |

## Employee Profile And Work Context

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `Age` | Numeric | Employee age in years. | Currently included. Review or exclude for any real deployment because it is personal data. |
| `BusinessTravel` | Categorical | Travel requirement: non-travel, travel rarely, or travel frequently. | Included after one-hot encoding. |
| `Department` | Categorical | Business department. | Included after one-hot encoding. |
| `DistanceFromHome` | Numeric | Distance between home and workplace. | Included. |
| `Education` | Ordinal numeric | Education level on the source dataset's 1-5 scale. | Included; scale definitions should be documented before real use. |
| `EducationField` | Categorical | Employee's education discipline. | Included after one-hot encoding. |
| `Gender` | Categorical | Employee gender. | Excluded from the model. |
| `JobLevel` | Ordinal numeric | Job seniority level on the source dataset's 1-5 scale. | Included. |
| `JobRole` | Categorical | Job title or functional role. | Included after one-hot encoding. |
| `MaritalStatus` | Categorical | Marital status. | Currently included; review or exclude for any real deployment because it is personal data. |
| `OverTime` | Categorical | Whether the employee works overtime. | Included after one-hot encoding. |

## Compensation And Performance

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `DailyRate` | Numeric | Daily pay-rate field in the synthetic source data. | Included. |
| `HourlyRate` | Numeric | Hourly pay-rate field in the synthetic source data. | Included. |
| `MonthlyIncome` | Numeric | Monthly income. | Included. |
| `MonthlyRate` | Numeric | Monthly rate field in the synthetic source data. | Included. |
| `PercentSalaryHike` | Numeric | Percentage salary increase. | Included. |
| `PerformanceRating` | Ordinal numeric | Performance rating on the source scale. | Included; must not be used for adverse employment action. |
| `StockOptionLevel` | Ordinal numeric | Stock-option level. | Included. |

## Satisfaction And Engagement

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `EnvironmentSatisfaction` | Ordinal numeric | Satisfaction with the work environment, on a 1-4 source scale. | Included. |
| `JobInvolvement` | Ordinal numeric | Level of job involvement, on a 1-4 source scale. | Included. |
| `JobSatisfaction` | Ordinal numeric | Job satisfaction, on a 1-4 source scale. | Included. |
| `RelationshipSatisfaction` | Ordinal numeric | Relationship satisfaction, on a 1-4 source scale. | Included. |
| `WorkLifeBalance` | Ordinal numeric | Work-life balance rating, on a 1-4 source scale. | Included. |

## Career History And Tenure

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `NumCompaniesWorked` | Numeric | Number of companies worked for previously. | Included. |
| `TotalWorkingYears` | Numeric | Total years of professional experience. | Included. |
| `TrainingTimesLastYear` | Numeric | Number of training events completed in the previous year. | Included. |
| `YearsAtCompany` | Numeric | Tenure with the current company. | Included. |
| `YearsInCurrentRole` | Numeric | Time in the current role. | Included. |
| `YearsSinceLastPromotion` | Numeric | Time since the last promotion. | Included. |
| `YearsWithCurrManager` | Numeric | Time reporting to the current manager. | Included. |

## Identifiers And Constant Fields

| Attribute | Type | Meaning | Model treatment |
|---|---|---|---|
| `EmployeeCount` | Numeric | Constant value of 1 for all source records. | Excluded because it has no predictive variation. |
| `EmployeeNumber` | Numeric | Synthetic employee identifier. | Excluded because identifiers must not be predictive inputs. |
| `Over18` | Categorical | Constant value of `Y` for all source records. | Excluded because it has no predictive variation. |
| `StandardHours` | Numeric | Constant value of 80 for all source records. | Excluded because it has no predictive variation. |

## Modeling Notes

- Numeric fields are median-imputed. Categorical fields are mode-imputed and one-hot encoded.
- The current model excludes `Gender`, identifiers, and constant columns.
- For any real-world use, review and minimize sensitive or personal fields such as `Age` and `MaritalStatus`; the project uses synthetic data for coursework only.
- Model outputs identify statistical association, not an employee's intent or the cause of attrition.
