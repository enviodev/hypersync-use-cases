import json, os, urllib.request
TOK=os.environ['ENVIO_API_TOKEN']
A={'Uniswap UniversalRouter A13f':'0xA13f7611115752DEB2B13813BDDE16A5073e4b45','UniversalRouter 1B34':'0x1B341FDD55d56F8E08409A2C25DDFad93Eb03C1a','Montra c6E9':'0xc6E9a8E1a99023B67067B8A3605403b8d7B3A157','Montra 38D3':'0x38D3ef3A06D18fA3286Fb5dEAfe611be725fcD15','Montra 6b12':'0x6b1216A40B65c83e9c9e18a562C446697B8cf8EC','Relay 0729':'0x0729E2a4716d9f7dD17858d5d504426D228697f7','GMGN 6c3C':'0x6c3C2eFa01a8240C00a683E36502F656f0c15Fd6','fomo E533':'0xE5339fC16b924C1415f436A20e09071F60Ba79Db','unverified b4D1':'0xb4D1b55Cd29717856e510Bb3326851b119cB348e'}
inv={v.lower():k for k,v in A.items()}
callers={k:set() for k in A}; allc=set()
fb,tb=14084456,14946121
while fb<tb:
    body={"from_block":fb,"to_block":tb,"transactions":[{"to":list(A.values()),"status":1}],"field_selection":{"transaction":["from","to"]}}
    r=urllib.request.Request('https://99901.hypersync.xyz/query',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+TOK})
    res=json.load(urllib.request.urlopen(r,timeout=180))
    for b in res.get('data',[]):
        for tx in b.get('transactions') or []:
            k=inv.get((tx.get('to') or '').lower())
            if k: callers[k].add(tx['from']); allc.add(tx['from'])
    fb=res['next_block']
for k,v in sorted(callers.items(),key=lambda x:-len(x[1])): print(k,len(v))
m=callers['Montra c6E9']|callers['Montra 38D3']|callers['Montra 6b12']; u=callers['Uniswap UniversalRouter A13f']|callers['UniversalRouter 1B34']
print('montra any',len(m),'uniswap routers any',len(u),'relay',len(callers['Relay 0729']),'union of all listed',len(allc))
