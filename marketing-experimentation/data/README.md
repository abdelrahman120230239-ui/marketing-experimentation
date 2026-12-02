# Dataset and provenance

Favio Vázquez’s *Marketing A/B Testing* dataset, Kaggle slug `faviovaz/marketing-ab-testing`, version 1, published October 20, 2021. Kaggle lists the dataset as CC0. The download script requests version 1 and verifies `marketing_AB.csv` against SHA-256 `de6ce8def1a6559e9e5ab364fce07cfe2e84f02dd407c3586eea55743c7e17f2`. [Kaggle data card](https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing) · [Publisher metadata via Kaggle API](https://www.kaggle.com/api/v1/datasets/view/faviovaz/marketing-ab-testing)

If the automated download fails, use Kaggle’s Download option, extract `marketing_AB.csv` into this directory, and compare its checksum with the hash above using `sha256sum data/marketing_AB.csv` from the root. The analysis accepts an alternate `--input` path and records whether the supplied bytes match the pinned release.

| Source field | Analysis field | Interpretation |
| --- | --- | --- |
| Unnamed index column | Dropped | Exported row index |
| `user id` | `user_id` | Identifier used to check row uniqueness and cross-arm duplication |
| `test group` | `group` | Recorded ad or PSA label |
| `converted` | `converted` | Publisher’s binary product-purchase flag |
| `total ads` | `total_ads` | Count of impressions as reported. PSA rows also have values |
| `most ads day` | `peak_day` | Day of week with most reported impressions |
| `most ads hour` | `peak_hour` | Hour of day with most reported impressions |

The file does not disclose the attribution window, experiment dates, impression timing relative to conversion, pre-assignment characteristics, or assignment logs. The peak day and hour are summaries of recorded exposure rather than event timestamps.
