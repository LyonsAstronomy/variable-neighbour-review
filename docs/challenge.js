'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const indistinct = {
    heading: 'An older reference',
    notes: 'The neighbour eclipses. Your reference separated the stars, but it was taken years earlier. The target’s variability could have changed since then.',
    description: 'The target and neighbour dip together. The old target reference is flat.',
    action: 2, seed: 2, depth: 3, shift: 0, reference: 0
  };
  // Synthetic flux changes in percentage points on each series’ own baseline.
  // "own" denotes the target-only depth. The leak model uses diluted depths.
  const cases = [
    {heading:'A second telescope', notes:'A sharper image series covers the same eclipses. It resolves both stars and shows the neighbour fading while the target stays steady to within 0.2%.',
      description:'The target dips by 2% and the neighbour by 6% at the same phases. The simultaneous target reference is flat.',
      seed:1,depth:2,own:0,reference:0,shift:0,action:1,
      why:'Only the neighbour varies here. Its light entered the target aperture. The simultaneous check could have detected a dip this large. Flag the pair for review before estimating any correction.'},
    {...indistinct,own:3,why:'The simulated target now has a genuine eclipse. The older data missed it and the target aperture excludes the neighbour. Removing the matching signal would erase the whole eclipse. A simultaneous resolved observation could settle this.'},
    {heading:'A busy field',notes:'Both light curves cover the neighbour’s eclipses. Your separate observation of the target was taken at the same time. Look for repeating dips at the same phases.',
      description:'The neighbour has two dips. Both the target and its separate reference show only small scatter.',
      seed:3,depth:0,own:0,reference:0,shift:0,action:0,
      why:'The simulated target is constant and no variation leaked in. There is no reason to subtract anything. In real data an undetectably weak variation could still be present.'},
    {heading:'Two moving stars',notes:'Sharper observations confirm that both stars vary. The separate target reference has one pair of dips. The wide target aperture has extra dips at the neighbour’s eclipse times.',
      description:'The target and reference dip near phases 0.4 and 0.9. Only the wide target curve also dips with the neighbour at 0.2 and 0.7.',
      seed:4,depth:3,own:4,reference:4,shift:0.2,action:1,
      why:'Both stars eclipse. Half the baseline light in the wide aperture comes from each star in this simulation. The target’s own 4% eclipse appears only 2% deep there, alongside 3% dips from its neighbour. Flag the extra dips and preserve the genuine ones.'},
    {...indistinct,own:0,why:'These are exactly the observations from case 2. This time the target is steady. The aperture includes enough neighbour light to produce the same dips. Seeking fresh evidence is still the best decision, even though the hidden truth changed.'}
  ];
  const choices = [...byId('choices').querySelectorAll('button')];
  const answers = [];
  let index = 0;
  const wave = x => Math.exp(-0.5*((x-0.20)/0.036)**2) + 0.48*Math.exp(-0.5*((x-0.70)/0.031)**2);
  function draw(c, reveal) {
    let seed = c.seed;
    const jitter = () => ((seed = (1664525*seed+1013904223)>>>0)/4294967296-0.5)*0.27;
    const xs = Array.from({length:101},(_,i)=>i/100);
    const X = p => 36 + 400*p;
    let svg = '<svg viewBox="0 0 464 369" role="img" aria-labelledby="graphTitle graphText"><title id="graphTitle">Three light curves</title><desc id="graphText">'+c.description+'</desc>';
    const curves = [
      ['Target aperture','#83edda',p=>c.shift ? -2*wave(p-c.shift)-3*wave(p) : -c.depth*wave(p)],
      ['Neighbour','#ffbd75',p=>-6*wave(p)],
      ['Target reference','#ccbeff',p=>-c.reference*wave(p-c.shift)]
    ];
    curves.forEach(([label,color,fn],i)=>{
      const Y = v => 38+104*i-9.6*v;
      svg+='<text x="36" y="'+(Y(0)-15)+'" fill="'+color+'" font-weight="600">'+label+'</text>';
      for(const v of [0,-3,-6]){
        svg+='<path d="M36 '+Y(v)+'h400" stroke="#385366"/><text x="24" y="'+(Y(v)+5)+'" text-anchor="end">'+v+'</text>';
      }
      for(const p of xs){
        svg+='<circle cx="'+X(p)+'" cy="'+Y(fn(p)+jitter())+'" r="1.85" fill="'+color+'"/>';
      }
      if(i===0 && reveal){
        svg+='<polyline stroke="white" fill="none" stroke-width="2.6" stroke-dasharray="6 5" points="'+xs.map(p=>X(p)+','+Y(-c.own*wave(p-c.shift))).join(' ')+'"/>';
      }
    });
    for(const p of [0,0.25,0.5,0.75,1])svg+='<text x="'+X(p)+'" y="331" text-anchor="middle">'+p+'</text>';
    byId('plot').innerHTML=svg+'<text x="236" y="360" text-anchor="middle">Orbital phase</text></svg>';
  }
  function show(focus=true){
    const c=cases[index];
    byId('exercise').hidden=false;
    byId('end').hidden=byId('solution').hidden=true;
    byId('choices').hidden=false;
    byId('counter').textContent='Case '+(index+1)+' of '+cases.length;
    byId('situation').textContent=c.heading;
    byId('description').textContent=c.description;
    byId('notes').textContent=c.notes;
    document.querySelectorAll('.track i').forEach((el,i)=>el.className=i<index?'done':i===index?'here':'');
    draw(c,false);
    if(focus) byId('exercise').scrollIntoView({block:'start'});
    if(focus) byId('situation').focus({preventScroll:true});
  }
  choices.forEach((button,n)=>button.addEventListener('click',()=>{
    if(answers.length!==index)return;
    const c=cases[index];
    answers.push(n);
    byId('choices').hidden=true;
    byId('solution').hidden=false;
    byId('verdict').textContent=(n===c.action?'Agreed · ':'Recommended · ')+choices[c.action].querySelector('b').textContent;
    byId('why').textContent=c.why;
    byId('next').textContent=index===cases.length-1?'See your results →':'Next case →';
    draw(c,true);
    byId('verdict').focus();
  }));
  byId('next').addEventListener('click',()=>{
    if(++index<cases.length)return show();
    byId('exercise').hidden=true;
    byId('end').hidden=false;
    byId('score').textContent=answers.filter((n,i)=>n===cases[i].action).length+' of 5 decisions matched';
    byId('lesson').textContent='Cases 2 and 5 looked identical but had different causes. Recognising uncertainty is the recommended decision in both. A matching period alone cannot identify the source.';
    byId('recap').replaceChildren(...cases.map((c,i)=>{
      const li=document.createElement('li');
      const title=n=>choices[n].querySelector('b').textContent;
      li.textContent=c.heading+' — '+title(answers[i])+(answers[i]===c.action?' ✓':'. Recommended action — '+title(c.action)+'.');
      return li;
    }));
    byId('score').focus();
  });
  byId('restart').addEventListener('click',()=>{index=answers.length=0;show()});
  show(false);
})();
