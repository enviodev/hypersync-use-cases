import json, os, sys, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
TOK=os.environ["ENVIO_API_TOKEN"]
HS='https://99901.hypersync.xyz/query'
RPC='https://99901.rpc.hypersync.xyz/'+TOK
def post(url,body,auth=True):
    h={'Content-Type':'application/json'}
    if auth: h['Authorization']='Bearer '+TOK
    for i in range(5):
        try:
            r=urllib.request.Request(url,data=json.dumps(body).encode(),headers=h)
            return json.load(urllib.request.urlopen(r,timeout=180))
        except Exception as e:
            time.sleep(3)
    raise
def ts(b): return int(post(RPC,{"jsonrpc":"2.0","id":1,"method":"eth_getBlockByNumber","params":[hex(b),False]},False)['result']['timestamp'],16)
head=int(post(RPC,{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]},False)['result'],16)
def block_at(t):
    lo,hi=0,head
    while lo<hi:
        m=(lo+hi)//2
        if ts(m)<t: lo=m+1
        else: hi=m
    return lo
def day(d):
    t0=int(dt.datetime.fromisoformat(d).replace(tzinfo=dt.timezone.utc).timestamp())
    b0,b1=block_at(t0),block_at(t0+86400)
    ok={}; ntx=0; fb=b0
    while fb<b1:
        res=post(HS,{"from_block":fb,"to_block":b1,"transactions":[{}],"field_selection":{"transaction":["from","nonce","status"]}})
        for blk in res.get('data',[]):
            for tx in blk.get('transactions',[]) or []:
                ntx+=1
                f=tx['from']; n=int(tx['nonce'],16) if isinstance(tx['nonce'],str) else tx['nonce']
                if n>ok.get(f,-1): ok[f]=n
        fb=res['next_block']
    s=len(ok); s5=sum(1 for v in ok.values() if v>=5)
    return f"{d},{b0},{b1},{ntx},{s},{s5}"
days=[(dt.date.fromisoformat(sys.argv[1])+dt.timedelta(i)).isoformat() for i in range((dt.date.fromisoformat(sys.argv[2])-dt.date.fromisoformat(sys.argv[1])).days+1)]
with ThreadPoolExecutor(4) as ex:
    for line in ex.map(day,days): print(line,flush=True)
