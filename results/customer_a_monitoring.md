# Customer A: model monitoring

The old model was trained on 2015 and 2016. The new model was trained on January to August 2018 and is shown only for months after its tuning window. PSI compares each month with the old model's training data: above 0.1 is worth a look, above 0.25 is a large shift.

![Share of fraud caught each month](monitoring.png)

| Month | Frauds | Caught by old model | Caught by new model | Old model alert rate | Score PSI | Most shifted input |
| --- | --- | --- | --- | --- | --- | --- |
| 2017-11 | 57 | 3.5% | - | 0.28% | 0.001 | `merchant_frauds_60d` 2.913 |
| 2017-12 | 196 | 3.1% | - | 0.28% | 0.001 | `merchant_frauds_60d` 1.658 |
| 2018-01 | 141 | 1.4% | - | 0.24% | 0.003 | `merchant_frauds_60d` 0.220 |
| 2018-02 | 181 | 0.6% | - | 0.24% | 0.002 | `merchant_frauds_60d` 0.040 |
| 2018-03 | 221 | 0.5% | - | 0.25% | 0.001 | `merchant_frauds_60d` 0.046 |
| 2018-04 | 260 | 0.0% | - | 0.22% | 0.001 | `merchant_frauds_60d` 0.017 |
| 2018-05 | 166 | 0.0% | - | 0.23% | 0.001 | `merchant_frauds_60d` 0.038 |
| 2018-06 | 148 | 0.0% | - | 0.25% | 0.001 | `merchant_frauds_60d` 0.026 |
| 2018-07 | 152 | 0.0% | - | 0.26% | 0.000 | `merchant_frauds_60d` 0.036 |
| 2018-08 | 209 | 1.0% | - | 0.27% | 0.001 | `merchant_frauds_60d` 0.026 |
| 2018-09 | 252 | 0.0% | - | 0.24% | 0.001 | `merchant_frauds_60d` 0.055 |
| 2018-10 | 177 | 1.1% | - | 0.23% | 0.001 | `merchant_frauds_60d` 0.104 |
| 2018-11 | 288 | 30.9% | - | 0.28% | 0.002 | `merchant_frauds_60d` 0.090 |
| 2018-12 | 225 | 9.3% | 87.6% | 0.26% | 0.001 | `merchant_frauds_60d` 0.008 |
| 2019-01 | 198 | 0.0% | 99.5% | 0.26% | 0.002 | `merchant_frauds_60d` 0.120 |
| 2019-02 | 156 | 0.0% | 98.7% | 0.28% | 0.002 | `merchant_frauds_60d` 0.051 |
| 2019-03 | 208 | 0.0% | 98.1% | 0.25% | 0.002 | `merchant_frauds_60d` 0.050 |
| 2019-04 | 213 | 0.0% | 98.6% | 0.25% | 0.002 | `merchant_frauds_60d` 0.048 |
| 2019-05 | 258 | 0.0% | 97.7% | 0.21% | 0.003 | `merchant_frauds_60d` 0.034 |
| 2019-06 | 204 | 0.5% | 99.5% | 0.62% | 0.001 | `merchant_frauds_60d` 0.032 |
| 2019-07 | 149 | 0.0% | 99.3% | 0.24% | 0.002 | `merchant_frauds_60d` 0.063 |
| 2019-08 | 242 | 0.4% | 98.8% | 0.25% | 0.002 | `merchant_frauds_60d` 0.047 |
| 2019-09 | 138 | 0.7% | 100.0% | 0.20% | 0.004 | `merchant_frauds_60d` 0.038 |
| 2019-10 | 270 | 0.0% | 97.8% | 0.23% | 0.002 | `merchant_frauds_60d` 0.058 |
| 2019-11 | 0 | - | - | 0.23% | 0.002 | `merchant_frauds_60d` 0.069 |
| 2019-12 | 0 | - | - | 0.22% | 0.002 | `merchant_frauds_60d` 0.075 |
| 2020-01 | 0 | - | - | 1.01% | 0.011 | `merchant_frauds_60d` 0.223 |
| 2020-02 | 0 | - | - | 1.38% | 0.016 | `merchant_frauds_60d` 2.913 |

Months with no frauds have no usable labels.
