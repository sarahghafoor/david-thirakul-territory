"""GitHub schedules use UTC; select the matching Eastern wall-clock slot."""
import argparse, datetime as dt, os
from zoneinfo import ZoneInfo

def due(kind,event,scheduled_cron,now=None):
    if event=='workflow_dispatch': return True
    now=now or dt.datetime.now(dt.timezone.utc)
    offset=int(now.astimezone(ZoneInfo('America/Toronto')).utcoffset().total_seconds()/3600)
    target='0 '+str(6-offset)+' * * 1' if kind=='procurement' else '30 '+str(7-offset)+' * * *'
    return scheduled_cron==target

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('kind',choices=['procurement','intelligence']);args=p.parse_args()
    result=due(args.kind,os.environ.get('GITHUB_EVENT_NAME'),os.environ.get('SCHEDULE_CRON'))
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('run='+str(result).lower()+'\n')
