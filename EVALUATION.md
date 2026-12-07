
# DNTE — Prototype Evaluation

## 1. Testing Summary

DNTE was evaluated through automated backend testing
and manual frontend testing.

Automated tests were conducted using Python's unittest
framework. Fixed departure times and controlled scenarios
were used where applicable to ensure reproducibility.

| Test Category | Executed | Passed | Failed |
|---|---:|---:|---:|
| Original system tests | 28 | 28 | 0 |
| User Report tests | 10 | 10 | 0 |
| Manual frontend checks | 15 | 15 | 0 |
| Total | 53 | 53 | 0 |

- Overall pass rate: 100%
- Recorded automated test execution time: 4.555 seconds
- Automated execution errors: 0

Complete automated test output is available in
test_results.txt.

## 2. Automated Testing

### Core System Requirements

| Requirement | Test Scenario | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| Func. 1.1 | GPS processing | Identify the nearest supported campus location. | Campus coordinates successfully processed. | Pass |
| Func. 1.1 | Invalid GPS input | Reject invalid, inaccurate or off-campus coordinates. | Invalid locations rejected. | Pass |
| Func. 1.2 | Manual location validation | Accept supported campus locations and reject invalid ones. | Location validation successful. | Pass |
| Func. 1.3 | Building-level comparison | Identify the fastest option at each building. | Correct options identified. | Pass |
| Func. 1.4 | Navigation assistance | Generate Google Maps walking directions URLs. | URL format and walking mode verified. | Pass |
| Func. 2.1 | Food preference filtering | Return matching establishments. | Matching results returned. | Pass |
| Func. 2.1 | Dietary filtering | Return establishments satisfying the selected dietary tag. | Dietary filtering verified. | Pass |
| Func. 2.1 | No matching establishments | Return an empty result. | Zero matching establishments returned. | Pass |
| Func. 2.2 | Operating hours | Exclude establishments that are closed or close before estimated completion. | Controlled closing scenarios passed. | Pass |
| Func. 3.2 | TTE calculation | TTE equals walking, waiting and preparation time within rounding tolerance. | Calculation verified. | Pass |
| Func. 3.2 | Time budget | Identify options within the available time. | Budget eligibility and counts verified. | Pass |
| Func. 3.3 | Fastest sorting | Sort establishments by ascending TTE. | Correct order returned. | Pass |
| Func. 3.3 | Closest sorting | Sort by walking time while preserving TTE rankings. | Ranking consistency maintained. | Pass |
| Supporting functionality | Controller integration | Process valid requests and reject invalid inputs. | API validation tests passed. | Pass |

### User Report Functionality

The User Report feature addresses Func. 3.1.3 and
the user feedback mechanism proposed in Deliverable 2.

Instead of directly modifying the historical estimator,
anonymous reports are used to identify potential
discrepancies requiring administrator review.

| Test Scenario | Expected Result | Observed Result | Status |
|---|---|---|---|
| Agreement with estimate | No review flag generated. | No flag generated. | Pass |
| API session validation | Enforce session ownership and demo restrictions. | Restrictions enforced. | Pass |
| Report before estimated arrival | Reject premature submission. | Submission rejected. | Pass |
| Visit cancellation | Allow users to cancel an active visit. | Visit cancelled. | Pass |
| Distinct sessions and time window | Count eligible distinct sessions within the defined period. | Session and time-window rules enforced. | Pass |
| Duplicate reports and cooldown | Prevent repeated submissions. | Restrictions enforced. | Pass |
| Expired visit | Reject reports after expiration. | Expired submission rejected. | Pass |
| Invalid answer or session | Reject unauthorized or invalid feedback. | Invalid requests rejected. | Pass |
| Multiple active visits | Allow only one active visit per session. | Additional visit rejected. | Pass |
| Administrator review threshold | Generate a flag after three distinct sessions report the same discrepancy within 60 minutes. | Review flag successfully generated. | Pass |

## 3. Manual Frontend Testing

Manual testing was conducted to evaluate the application's
user interactions and responsive interface.

| ID | Test Scenario | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| FE-01 | Location selection | Refresh dining results. | Results updated correctly. | Pass |
| FE-02 | Food preference filtering | Display associated establishments. | Correct establishments displayed. | Pass |
| FE-03 | Multiple dietary preferences | Apply selected dietary tags together. | Combined filtering worked. | Pass |
| FE-04 | Time budget | Distinguish options within and outside the budget. | Options correctly separated. | Pass |
| FE-05 | Sorting | Reorder results by Closest or Fastest. | Both sorting modes worked. | Pass |
| FE-06 | Departure time | Update estimates for the selected time. | Estimates updated. | Pass |
| FE-07 | Campus map | Allow interaction with building markers. | Markers were interactive. | Pass |
| FE-08 | Establishment details | Display dining information and time breakdown. | Details displayed correctly. | Pass |
| FE-09 | Google Maps | Open directions to the intended destination. | Correct destinations opened. | Pass |
| FE-10 | GPS display | Display My location and nearby building information. | Approximate location displayed correctly. | Pass |
| FE-11 | Desktop responsiveness | Display correctly at desktop widths. | Desktop layout worked. | Pass |
| FE-12 | Mobile responsiveness | Display correctly at mobile widths. | Mobile layout worked. | Pass |
| FE-13 | Collapsible mobile filters | Allow users to hide and expand filters. | Controls worked correctly. | Pass |
| FE-14 | Mobile food navigation | Allow horizontal scrolling of food preferences. | Horizontal scrolling worked. | Pass |
| FE-15 | Browser console | Produce no console errors during tested interactions. | No console errors observed. | Pass |

All 15 manual frontend checks passed.

## 4. Known Limitations

- Historical queue observations are synthetically generated.
  Real-world prediction accuracy has not been validated.

- Walking distances are geographically approximated rather
  than calculated using actual pedestrian routes.

- Preparation times use establishment-category constants
  rather than individual order information.

- GPS identifies an approximate campus location rather
  than using the user's exact coordinates for all calculations.

- Some operating hours and food classifications are inferred
  and may not reflect current conditions.

- User reports are subjective and may be unreliable.
  Therefore, reports are stored separately from historical
  observations and cannot directly modify the estimator.

- Anonymous session restrictions reduce duplicate reporting
  but cannot guarantee that each session represents a
  different individual.

- Live POS integration, automated daily scraping and hourly
  historical logging are not implemented.

- Production-level performance, scalability, availability,
  security and accessibility have not been formally evaluated.

## 5. Areas for Future Improvement

- Collect actual historical queue observations and validate
  the accuracy of the statistical estimation model.

- Use administrator review flags to identify establishments
  requiring additional observations.

- Develop an administrator dashboard for reviewing and
  resolving reported discrepancies.

- Strengthen protection against unreliable or deliberately
  manipulated user reports.

- Integrate actual pedestrian routing and more precise
  location-based calculations.

- Improve the accuracy of operating schedules and dietary
  information.

- Conduct production-level performance, accessibility
  and usability testing.

- Evaluate actual time savings through campus user studies.

## 6. Overall Evaluation

All 38 automated tests and 15 manual frontend checks passed,
demonstrating that the tested system components and user
interactions function as expected.

The prototype successfully demonstrates the core Compare
Dining Options use case by allowing users to compare
establishments based on total estimated time rather than
proximity alone.

The additional User Report mechanism establishes a feedback
loop while preserving the integrity of the historical dataset.

However, successful software testing does not establish
real-world waiting-time prediction accuracy or actual time
savings. Further empirical evaluation is required.

The prototype demonstrates the feasibility of DNTE as a
campus dining decision-support system.
