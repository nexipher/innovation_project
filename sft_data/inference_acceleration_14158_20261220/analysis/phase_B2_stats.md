## phase B2 | runtime=shared_batch concurrency=6
- records=30/30 failures=0 wall=462.16s img/h=233.69 amortized=15.40s/img session P50/P95=79.80/175.87s
- accuracy=26/30 (0.8667) BA=0.8750 P/R/F1=1.0000/0.8333/0.9091 real_fp=0/12 fake_missed=2 fake_abstain=1 abstain=2
- calls={'probe': 28, 'trufor': 15, 'pim': 5} total=48 mean=1.60 first={'probe': 28, 'trufor': 0, 'pim': 2} single=15/30 turns=95 mean=3.17 retries=6 truncated=1 budget=0
- tokens in/out=906418/19348 decode=55.35 tok/s util=93.99% peak=35.84GB
- batch_sizes={'1': 3, '2': 4, '3': 2, '4': 6, '5': 6, '6': 5} batches=26 queue_wait_sum=636.18s reduced=4 selection_rejections={'length_spread': 6} attempt_rejections={}
