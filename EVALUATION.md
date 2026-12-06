
# DNTE — Prototype Evaluation

## 1. Test Scenarios and Results

The prototype was evaluated using Python's unittest framework.
The automated tests cover the core Compare Dining Options
use case and its supporting system components.

A fixed departure date and time were used where applicable
to ensure reproducibility.

### Automated Test Summary

| Metric | Observed Result |
|---|---:|
| Total tests | 28 |
| Passed | 28 |
| Failed | 0 |
| Errors | 0 |
| Pass rate | 100% |
| Total execution time | 4.555 seconds |

### Expected vs. Observed Results

| Requirement | Test Scenario | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| Func. 1.1 | GPS location processing | Identify the nearest supported campus location. | Valid campus coordinates successfully processed. | Pass |
| Func. 1.1 | Invalid GPS input | Reject invalid, inaccurate or off-campus coordinates. | Invalid locations rejected. | Pass |
| Func. 1.2 | Manual location validation | Accept valid campus buildings and reject invalid ones. | Building validation passed. | Pass |
| Func. 1.3 | Building-level dining comparison | Identify the fastest dining option at each building. | Correct options identified by the Model. | Pass |
| Func. 1.4 | Navigation assistance | Generate Google Maps walking directions URLs. | URL format and walking mode verified. | Pass |
| Func. 2.1 | Food preference filtering | Return establishments matching the selected preference. | Matching results returned. | Pass |
| Func. 2.1 | Dietary filtering | Return establishments satisfying the selected dietary tag. | Dietary filtering verified. | Pass |
| Func. 2.1 | No matching establishments | Return an empty result. | Zero matching establishments returned. | Pass |
| Func. 2.2 | Operating hours | Exclude closed establishments and those closing before estimated completion. | Controlled closing scenarios passed. | Pass |
| Func. 3.2 | TTE calculation | Total time equals walking, waiting and preparation time within rounding tolerance. | Calculation verified. | Pass |
| Func. 3.2 | Time budget | Correctly identify options within the available time. | Budget eligibility and counts verified. | Pass |
| Func. 3.3 | Dining option ranking | Sort establishments by ascending TTE. | Correct sorting and ranking verified. | Pass |
| Func. 3.3 | Alternative sorting | Sort by walking time while preserving TTE rankings. | Ranking consistency maintained. | Pass |
| Supporting functionality | Controller and API integration | Process valid requests and reject invalid inputs. | API integration tests passed. | Pass |

The table summarizes the main scenarios covered by the
28 automated tests. The complete test output is available
in test_results.txt.

### Manual Frontend Testing

| Test Scenario | Expected Result | Observed Result | Status |
|---|---|---|---|
| Location and preference selection | Display updated dining options. | Pending | Pending |
| Time budget and sorting | Display correctly ordered and classified results. | Pending | Pending |
| Departure time adjustment | Refresh estimates based on the selected time. | Pending | Pending |
| GPS interface | Display the user's approximate campus location. | Pending | Pending |
| Interactive campus map | Display dining options associated with selected markers. | Pending | Pending |
| Google Maps directions | Open directions to the intended establishment. | Pending | Pending |
| Desktop and mobile interfaces | Display responsive and functional layouts. | Pending | Pending |

## 2. Known Limitations

- Historical queue observations are synthetically generated.
  Real-world prediction accuracy has not been validated.

- Walking distances are approximated using geographic
  coordinates rather than actual pedestrian routes.

- Preparation times are assumed constants based on
  establishment categories.

- GPS identifies the nearest supported campus location
  rather than calculating from the user's exact position.

- Some operating hours and food classifications are
  inferred and may not reflect current conditions.

- Live queue monitoring, POS integration, user-reported
  queue updates, automated daily scraping and hourly
  historical logging are not implemented.

- Production-level performance, scalability, availability,
  security and accessibility requirements have not been
  formally evaluated.

## 3. Areas for Future Improvement

- Collect actual historical queue observations and validate
  the accuracy of the statistical estimation model.

- Incorporate user-reported queue information through
  additional wait-time data sources.

- Integrate actual pedestrian routing and more precise
  location-based calculations.

- Improve the accuracy of operating hours, food preferences
  and dietary information.

- Conduct performance, accessibility and usability testing.

- Deploy the system through a production HTTPS environment
  for wider campus accessibility.

## 4. Overall Evaluation

All 28 automated tests passed, demonstrating that the
implemented backend components and business rules function
as expected under the tested conditions.

The prototype demonstrates the core concept of comparing
campus dining options based on total estimated time rather
than proximity alone.

However, successful software testing does not establish
real-world waiting-time prediction accuracy or actual time
savings. These require empirical observations and further
evaluation.
