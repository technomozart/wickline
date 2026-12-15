const $ = selector => document.querySelector(selector);
const buttons = [...document.querySelectorAll('.questions button')];
const examples = [
  [$('#response').textContent, $('#follow').textContent],
  ['The mint authority is off, but the freeze authority is still active. Whoever controls it could freeze token accounts. I’d check who holds that power before trusting the chart.', 'Next, ask “Which permissions are still active?”'],
  ['Three posts repeat the same announcement. The first buys came before those posts, so they don’t explain the start of this move. I haven’t found the original source yet.', 'Next, ask “Compare the first post with the first volume spike.”'],
  ['A half SOL position falling 30 percent with a further 5 percent of slippage loses about 0.178 SOL after these costs. With no recovery, the loss grows to 0.507 SOL.', 'Paper example with a 1% fee each way and 0.002 SOL in fixed costs.'],
  ['This is a perpetual contract. Funding can change your balance even if the price stays flat. Let’s compare the mark price, funding payments and margin mode.', 'Next, ask “What would change my liquidation price?”']
];
const listen = $('#listen');
const synth = window.speechSynthesis;
let utterance;
function resetAudio(){
  utterance = null;
  listen.querySelector('span').textContent = 'Read aloud';
  $('#audioStatus').textContent = '';
}
function stopAudio(){
  if (utterance) { resetAudio(); synth.cancel(); }
}
buttons.forEach((button,i)=>button.addEventListener('click',()=>{
  stopAudio(); resetAudio();
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  $('#response').textContent = examples[i][0];
  $('#follow').textContent = examples[i][1];
}));
if (synth && 'SpeechSynthesisUtterance' in window) {
  listen.hidden=false;
  listen.addEventListener('click',()=>{
    if(utterance){stopAudio(); return}
    resetAudio();
    const speech=new SpeechSynthesisUtterance($('#response').textContent.replace(/\bSOL\b/g,'Solana'));
    utterance=speech;
    speech.lang='en-US';
    speech.onend=()=>{if(utterance===speech)resetAudio()};
    speech.onerror=()=>{
      if(utterance!==speech)return;
      resetAudio();$('#audioStatus').textContent='Your browser couldn’t play speech. The full example is above.';
    };
    listen.querySelector('span').textContent='Stop reading';
    synth.speak(speech);
  });
  window.addEventListener('pagehide',stopAudio);
}
for(const button of document.querySelectorAll('[data-copy]')) {
  const label=button.querySelector('span'), original=label.textContent;
  let timer;
  button.addEventListener('click',async()=>{
    const source=document.getElementById(button.dataset.copy);
    try{
      await navigator.clipboard.writeText(source.textContent.trim());
      $('#copyStatus').textContent='';
      clearTimeout(timer);
      label.textContent='Copied';
      timer=setTimeout(()=>label.textContent=original,2000);
    } catch {
      if(source.closest('details'))source.closest('details').open=true;
      const range=document.createRange();
      range.selectNodeContents(source);
      const selection=window.getSelection();
      selection.removeAllRanges();selection.addRange(range);
      $('#copyStatus').textContent='Text selected. Use your device’s Copy action.';
    }
  });
}
