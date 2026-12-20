## phase A1 | runtime=baseline concurrency=1
- records=30/30 failures=0 wall=519.50s img/h=207.89 amortized=17.32s/img session P50/P95=13.60/29.83s
- accuracy=24/30 (0.8000) BA=0.7500 P/R/F1=0.8182/1.0000/0.9000 real_fp=4/12 fake_missed=0 fake_abstain=0 abstain=2
- calls={'probe': 27, 'trufor': 9, 'pim': 5} total=41 mean=1.37 first={'probe': 27, 'trufor': 1, 'pim': 2} single=22/30 turns=80 mean=2.67 retries=9 truncated=0 budget=0
- tokens in/out=762835/15433 decode=35.99 tok/s util=90.86% peak=22.12GB
- batch_sizes={} batches=0 queue_wait_sum=0.00s reduced=0 selection_rejections={} attempt_rejections={}
