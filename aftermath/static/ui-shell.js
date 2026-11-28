'use strict';
(() => {
  const byId = id => document.getElementById(id);
  const narrow = matchMedia('(max-width:800px)');
  const toggle = byId('sidebar-toggle');
  const backdrop = byId('sidebar-backdrop');
  const detailsToggle = byId('details-toggle');
  const authority = byId('authority-panel');
  const compact = matchMedia('(max-width:1000px)');
  if (compact.matches && !narrow.matches) document.body.classList.add('nav-collapsed');
  function updateNavigation() {
    const expanded = narrow.matches ? document.body.classList.contains('drawer-open') : !document.body.classList.contains('nav-collapsed');
    toggle.setAttribute('aria-expanded', String(expanded));
    toggle.setAttribute('aria-label', expanded ? 'Collapse navigation' : 'Open navigation');
    backdrop.hidden = !narrow.matches || !expanded;
  }
  function closeNavigation() { document.body.classList.remove('drawer-open'); updateNavigation(); }
  toggle.addEventListener('click', () => {
    document.body.classList.toggle(narrow.matches ? 'drawer-open' : 'nav-collapsed');
    updateNavigation();
  });
  backdrop.addEventListener('click', closeNavigation);
  document.querySelectorAll('.nav').forEach(button => button.addEventListener('click', () => { if (narrow.matches) closeNavigation(); }));
  function setDetails(show) {
    document.body.classList.toggle('details-hidden', !show);
    authority.hidden = !show;
    if (show) authority.open = true;
    detailsToggle.textContent = show ? 'Hide details' : 'Show details';
    detailsToggle.setAttribute('aria-expanded', String(show));
  }
  detailsToggle.addEventListener('click', () => setDetails(authority.hidden));
  document.querySelector('.details-close-control')?.addEventListener('click', event => { event.preventDefault(); event.stopPropagation(); setDetails(false); });
  narrow.addEventListener('change', () => { closeNavigation(); setDetails(!narrow.matches); });
  compact.addEventListener('change', () => { document.body.classList.toggle('nav-collapsed', compact.matches && !narrow.matches); updateNavigation(); });
  setDetails(!narrow.matches);
  updateNavigation();

  let activePopover = null;
  function closePopover(restoreFocus = false) {
    if (!activePopover) return;
    const {panel, trigger} = activePopover;
    panel.remove(); trigger.setAttribute('aria-expanded', 'false');
    activePopover = null;
    if (restoreFocus) trigger.focus();
  }
  function enhanceSelect(select) {
    const shell = document.createElement('div'); shell.className = 'select-shell';
    select.before(shell); shell.append(select);
    select.classList.add('enhanced-select'); select.tabIndex = -1; select.setAttribute('aria-hidden', 'true');
    const trigger = document.createElement('button'); trigger.type = 'button'; trigger.className = 'select-trigger';
    trigger.id = select.id + '-trigger'; trigger.setAttribute('aria-haspopup', 'listbox'); trigger.setAttribute('aria-expanded', 'false');
    const label = document.createElement('span'); const arrow = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    arrow.setAttribute('width','15'); arrow.setAttribute('height','15'); arrow.setAttribute('viewBox','0 0 20 20'); arrow.setAttribute('fill','none'); arrow.setAttribute('stroke','currentColor'); arrow.setAttribute('stroke-width','1.5'); arrow.setAttribute('aria-hidden','true');
    const path = document.createElementNS('http://www.w3.org/2000/svg','path'); path.setAttribute('d','m5 7.5 5 5 5-5'); arrow.append(path);
    trigger.append(label,arrow); shell.append(trigger);
    const originalLabel = document.querySelector('label[for="' + select.id + '"]');
    if (originalLabel) { originalLabel.htmlFor = trigger.id; trigger.setAttribute('aria-label', originalLabel.textContent); }
    function sync() { label.textContent = select.selectedOptions[0]?.textContent || 'Choose an option'; trigger.disabled = select.disabled; trigger.title = label.textContent; }
    function open() {
      if (activePopover?.trigger === trigger) { closePopover(); return; }
      closePopover();
      const panel = document.createElement('div'); panel.id = select.id + '-options'; panel.className = 'select-popover'; panel.setAttribute('role','listbox'); panel.setAttribute('aria-label', originalLabel?.textContent || 'Options');
      trigger.setAttribute('aria-controls', panel.id); trigger.setAttribute('aria-expanded','true');
      const options = [...select.options].filter(option => !option.hidden);
      for (const option of options) {
        const item = document.createElement('button'); item.type='button'; item.className='select-option'; item.setAttribute('role','option'); item.setAttribute('aria-selected',String(option.selected)); item.tabIndex=-1; item.textContent=option.textContent; item.disabled=option.disabled;
        item.addEventListener('click', () => { select.value=option.value; select.dispatchEvent(new Event('input',{bubbles:true})); select.dispatchEvent(new Event('change',{bubbles:true})); sync(); closePopover(true); }); panel.append(item);
      }
      document.body.append(panel);
      const rect=trigger.getBoundingClientRect(), width=Math.min(Math.max(rect.width,240),innerWidth-24);
      const below=innerHeight-rect.bottom-12, above=rect.top-12, useAbove=below<170 && above>below;
      const height=Math.max(80,Math.min(320,useAbove?above:below));
      panel.style.width=width+'px'; panel.style.maxHeight=height+'px';
      panel.style.left=Math.max(12,Math.min(rect.left,innerWidth-width-12))+'px';
      if (useAbove) panel.style.bottom=(innerHeight-rect.top+6)+'px'; else panel.style.top=(rect.bottom+6)+'px';
      activePopover={panel,trigger};
      const selected=panel.querySelector('[aria-selected=true]'); (selected || panel.querySelector('button:not(:disabled)'))?.focus();
      selected?.scrollIntoView({block:'nearest'});
      panel.addEventListener('keydown', event => {
        const items=[...panel.querySelectorAll('button:not(:disabled)')]; let index=items.indexOf(document.activeElement);
        if (event.key==='Escape') { event.preventDefault(); closePopover(true); return; }
        if (event.key==='Tab') { closePopover(); return; }
        if (!['ArrowDown','ArrowUp','Home','End'].includes(event.key)) return;
        event.preventDefault(); index=event.key==='Home'?0:event.key==='End'?items.length-1:(index+(event.key==='ArrowDown'?1:-1)+items.length)%items.length; items[index]?.focus();
      });
    }
    trigger.addEventListener('click', open);
    trigger.addEventListener('keydown', event => { if (['ArrowDown','ArrowUp'].includes(event.key)) { event.preventDefault(); open(); } });
    select.addEventListener('change', sync);
    new MutationObserver(sync).observe(select,{childList:true,subtree:true,attributes:true,attributeFilter:['disabled']});
    sync();
  }
  enhanceSelect(byId('scenario')); enhanceSelect(byId('state-filter'));
  document.addEventListener('pointerdown', event => { if (activePopover && !activePopover.panel.contains(event.target) && !activePopover.trigger.contains(event.target)) closePopover(); });
  document.addEventListener('keydown', event => { if (event.key==='Escape') { closePopover(true); closeNavigation(); } });
  window.addEventListener('resize', () => closePopover());
  window.addEventListener('scroll', () => closePopover(), {passive:true});
})();
