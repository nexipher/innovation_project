## phase B1 | runtime=shared_batch concurrency=6
- records=30/30 failures=0 wall=381.67s img/h=282.96 amortized=12.72s/img session P50/P95=58.80/140.91s
- accuracy=27/30 (0.9000) BA=0.8750 P/R/F1=0.8571/1.0000/0.9231 real_fp=3/12 fake_missed=0 fake_abstain=0 abstain=0
- calls={'probe': 27, 'trufor': 10, 'pim': 4} total=41 mean=1.37 first={'probe': 27, 'trufor': 1, 'pim': 2} single=21/30 turns=84 mean=2.80 retries=8 truncated=0 budget=0
- tokens in/out=807526/16331 decode=58.93 tok/s util=93.63% peak=36.19GB
- batch_sizes={'1': 3, '2': 2, '3': 1, '4': 7, '5': 6, '6': 4} batches=23 queue_wait_sum=530.88s reduced=3 selection_rejections={'length_spread': 4} attempt_rejections={}
