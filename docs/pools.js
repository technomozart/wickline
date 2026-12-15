// Read only. Token names and descriptions are never displayed or passed to an assistant.
(() => {
  const input = document.getElementById('mint');
  const form = document.getElementById('lookup');
  const status = document.getElementById('marketStatus');
  const results = document.getElementById('results');
  const submit = form.querySelector('button[type=submit]');
  const alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  const usd = new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2});
  let active;
  function valid(value) {
    if(typeof value!=='string'||value.length<32||value.length>44)return false;
    let n=0n;
    for(const c of value){
      const k=alphabet.indexOf(c);
      if(k<0)return false;
      n=58n*n+BigInt(k);
    }
    return (n===0n?0:Math.ceil(n.toString(2).length/8))+value.match(/^1*/)[0].length===32;
  }
  function clear(){
    if(active)active.abort();
    active=null;
    status.textContent='';
    results.replaceChildren();
    submit.disabled=false;
  }
  function add(box,tag,text){
    const node=document.createElement(tag);
    node.textContent=text;
    box.append(node);
    return node;
  }
  function show(rows,mint){
    if(!Array.isArray(rows))throw Error();
    const pools=new Map();
    for(const r of rows){
      if(r?.chainId==='solana'&&r.baseToken?.address===mint&&valid(r.pairAddress)&&
         valid(r.quoteToken?.address)&&r.quoteToken.address!==mint&&
         Number.isFinite(r.liquidity?.usd)&&r.liquidity.usd>0&&!pools.has(r.pairAddress))
        pools.set(r.pairAddress,r);
    }
    const list=[...pools.values()].sort((a,b)=>b.liquidity.usd-a.liquidity.usd);
    if(!list.length){
      status.textContent='No returned Solana pool matched this base mint with reported positive liquidity. Check the mint and launch stage. This does not establish whether a token exists.';
      return;
    }
    status.textContent='DEX Screener • Retrieved '+new Date().toISOString().slice(11,19)+' UTC. Showing '+Math.min(3,list.length)+' of '+list.length+' matching pools by reported liquidity.';
    for(const row of list.slice(0,3)){
      const box=add(results,'section','');
      const name=typeof row.dexId==='string'&&/^[a-z0-9_.-]{1,30}$/i.test(row.dexId)?row.dexId:'Unlabeled venue';
      const a=add(box,'a',name+' ↗');
      a.href='https://dexscreener.com/solana/'+row.pairAddress;
      add(box,'strong','Liquidity '+usd.format(row.liquidity.usd));
      const volume=row.volume?.h1;
      add(box,'span','1h volume '+(Number.isFinite(volume)&&volume>=0?usd.format(volume):'unknown'));
      add(box,'code','Pair  '+row.pairAddress);
      add(box,'code','Quote mint  '+row.quoteToken.address);
    }
    add(results,'p','Match the pair to Axiom before comparing data. Observation time, control of the mint and actual proceeds for your size remain unverified.');
  }
  input.addEventListener('input',clear);
  document.getElementById('exampleMint').addEventListener('click',()=>{
    input.value='So11111111111111111111111111111111111111112';
    form.requestSubmit();
  });
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    clear();
    const mint=input.value.trim();
    if(!valid(mint)){status.textContent='Use one complete public Solana mint. A name or partial address cannot identify a token.';return}
    const request=new AbortController();
    active=request;
    const timeout=setTimeout(()=>request.abort(),9000);
    submit.disabled=true;status.textContent='Checking public pools…';
    try{
      const response=await fetch('https://api.dexscreener.com/token-pairs/v1/solana/'+mint,
        {signal:request.signal,redirect:'error',credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store'});
      if(!response.ok)throw Error();
      const data=await response.json();
      if(active===request)show(data,mint);
    }catch{
      if(active===request){
        results.replaceChildren();
        status.textContent='Pool data unavailable. Retry later or use the Codex mint checker. No result was inferred.';
      }
    }finally{
      clearTimeout(timeout);
      if(active===request){submit.disabled=false;active=null}
    }
  });
})();
