from datetime import datetime, timedelta
f=lambda s: datetime.strptime(s,'%H:%M:%S')
for name,hashed,ms,first,last in [('records-s09','14:23:31',910023,'14:24:04','14:38:15'),('vnext-infra-fixes3','14:23:31',823894,'14:24:09','14:37:10'),('fixes4-check','14:46:27',278458,'14:46:46','14:50:55'),('p02','14:38:29',641762,'14:38:52','14:48:50')]:
    end=f(hashed)+timedelta(milliseconds=ms)
    print(name,'earliest_end',end.strftime('%H:%M:%S.%f')[:12],'last_printed',last,'gap_s',round((end-f(last)).total_seconds(),1),'first_after_hash_s',(f(first)-f(hashed)).total_seconds())
print('1028+613 =',1028+613,'; 1585+5 =',1585+5,'; 131+5 =',131+5,'; 14:20:16+90min =',(f('14:20:16')+timedelta(minutes=90)).strftime('%H:%M:%S'))
