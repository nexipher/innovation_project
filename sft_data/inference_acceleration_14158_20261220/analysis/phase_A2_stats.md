## phase A2 | runtime=baseline concurrency=1
- records=30/30 failures=0 wall=699.23s img/h=154.46 amortized=23.31s/img session P50/P95=21.84/37.42s
- accuracy=27/30 (0.9000) BA=0.9028 P/R/F1=1.0000/0.8889/0.9412 real_fp=0/12 fake_missed=2 fake_abstain=0 abstain=1
- calls={'probe': 28, 'trufor': 17, 'pim': 7} total=52 mean=1.73 first={'probe': 28, 'trufor': 1, 'pim': 1} single=14/30 turns=100 mean=3.33 retries=5 truncated=1 budget=0
- tokens in/out=963676/20872 decode=35.82 tok/s util=91.52% peak=24.07GB
- batch_sizes={} batches=0 queue_wait_sum=0.00s reduced=0 selection_rejections={} attempt_rejections={}
