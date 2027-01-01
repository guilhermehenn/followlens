(() => {
  'use strict';

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const clone = id => $('#' + id).content.cloneNode(true);
  const root = document.documentElement;
  root.classList.add('js');

  // Tema

  const theme = $('#theme');
  const systemDark = matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => root.dataset.theme ? root.dataset.theme === 'dark' : systemDark.matches;
  const nameTheme = () => theme.setAttribute('aria-label', isDark() ? 'Usar o tema claro' : 'Usar o tema escuro');
  theme.addEventListener('click', () => {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    nameTheme();
  });
  systemDark.addEventListener('change', nameTheme);
  nameTheme();

  // Guia de exportação

  const guide = $('#guide');
  $('#open-guide').addEventListener('click', () => {
    guide.showModal();
    $('.guide-body').focus(); // As setas e Page Down já rolam o texto.
    $('.guide-body').scrollTop = 0;
  });
  $('#close-guide').addEventListener('click', () => guide.close());
  guide.addEventListener('click', event => {
    if (event.target === guide) guide.close();
  });

  // Lista suspensa. A do navegador (<select>) muda de aparência em cada sistema.
  // O teclado segue o padrão "select-only combobox" do WAI-ARIA.

  function createSelect(host, onChange) {
    host.append(clone('select'));
    const button = $('button', host);
    const list = $('ul', host);
    const text = $('.value', host);
    let options = [];
    let value;
    let active = 0;
    let typed = '';
    let typedAt = 0;
    list.id = host.id + '-list';
    list.setAttribute('aria-label', host.dataset.label);
    button.setAttribute('aria-controls', list.id);

    const isOpen = () => !list.hidden;
    const indexOfValue = () => Math.max(0, options.findIndex(option => option.value === value));

    function setActive(index) {
      active = Math.max(0, Math.min(options.length - 1, index));
      [...list.children].forEach((item, i) => item.classList.toggle('active', i === active));
      button.setAttribute('aria-activedescendant', list.children[active].id);
      list.children[active].scrollIntoView({ block: 'nearest' });
    }
    function open() {
      if (isOpen()) return;
      list.hidden = false;
      button.setAttribute('aria-expanded', 'true');
      const space = innerHeight - button.getBoundingClientRect().bottom;
      host.classList.toggle('above', space < list.offsetHeight + 12 && button.getBoundingClientRect().top > space);
      setActive(indexOfValue());
    }
    function close() {
      list.hidden = true;
      button.setAttribute('aria-expanded', 'false');
      button.removeAttribute('aria-activedescendant');
    }
    function show() {
      const current = options[indexOfValue()];
      text.textContent = current.label;
      button.setAttribute('aria-label', host.dataset.label + ': ' + current.label);
      [...list.children].forEach((item, i) => item.setAttribute('aria-selected', String(options[i].value === value)));
    }
    function pick(index) {
      const changed = options[index].value !== value;
      value = options[index].value;
      show();
      close();
      if (changed) onChange(value);
    }
    const isTyping = () => Date.now() - typedAt < 600;
    function typeahead(key) {
      typed = isTyping() ? typed + key : key;
      typedAt = Date.now();
      const index = options.findIndex(option => normalize(option.label).startsWith(normalize(typed)));
      if (index >= 0) setActive(index);
    }

    button.addEventListener('click', () => isOpen() ? close() : open());
    button.addEventListener('blur', close);
    button.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const { key } = event;
      if (!isOpen()) {
        if (!['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(key)) return;
        open();
      } else if (key === 'Enter' || (key === ' ' && !isTyping())) {
        pick(active);
      } else if (key === 'Tab') {
        pick(active);
        return;
      } else if (key === 'Escape') {
        close();
      } else if (key === 'ArrowDown' || key === 'ArrowUp') {
        setActive(active + (key === 'ArrowDown' ? 1 : -1));
      } else if (key === 'Home' || key === 'End') {
        setActive(key === 'Home' ? 0 : options.length - 1);
      } else if (key.length === 1) {
        typeahead(key);
      } else {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
    });
    // O foco fica no botão: sem isto, clicar em uma opção o perderia antes da escolha.
    list.addEventListener('pointerdown', event => event.preventDefault());
    list.addEventListener('mousedown', event => event.preventDefault());
    list.addEventListener('pointermove', event => {
      const index = [...list.children].indexOf(event.target.closest('li'));
      if (index >= 0 && index !== active) setActive(index);
    });
    list.addEventListener('click', event => {
      const index = [...list.children].indexOf(event.target.closest('li'));
      if (index >= 0) pick(index);
    });

    return {
      host,
      get value() { return value; },
      set(newOptions, newValue) {
        options = newOptions;
        value = newValue;
        list.replaceChildren(...options.map((option, i) => {
          const item = clone('option').firstElementChild;
          item.id = list.id + '-' + i;
          $('span', item).textContent = option.label;
          return item;
        }));
        show();
        close();
      },
      focus: () => button.focus()
    };
  }

  // Dados

  const normalize = text => text.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
    .toLocaleLowerCase('pt-BR').replace(/\s+/g, ' ').trim();
  const collator = new Intl.Collator('pt-BR', { sensitivity: 'base', numeric: true });
  const format = new Intl.NumberFormat('pt-BR').format;
  const byUser = (a, b) => collator.compare(a.key, b.key) || collator.compare(a.user, b.user);
  // Sem data ou sem nome, o perfil fica no fim, seja qual for a ordem.
  const orders = {
    newest: { label: 'Mais recentes', compare: (a, b) => b.stamp - a.stamp || byUser(a, b) },
    oldest: { label: 'Mais antigos', compare: (a, b) => !a.stamp - !b.stamp || a.stamp - b.stamp || byUser(a, b) },
    az: { label: '@ de A a Z', compare: byUser },
    za: { label: '@ de Z a A', compare: (a, b) => byUser(b, a) },
    name: { label: 'Nome', compare: (a, b) => !a.name - !b.name || collator.compare(a.name, b.name) || byUser(a, b) }
  };
  const PAGE = 25;
  const sizes = [
    { value: PAGE, label: '25 por página' }, { value: 50, label: '50 por página' },
    { value: 100, label: '100 por página' }, { value: 0, label: 'Todos' }
  ];

  const tabs = $$('.tab');
  const views = $$('.listing').map((section, index) => ({
    section, tab: tabs[index], page: $('.page', section), table: $('.table', section),
    rows: null, orders: [], order: '', query: '', start: 0, size: PAGE, frame: 0
  }));
  const links = $('main').dataset.links === 'on';
  let current;

  // Cada <template> traz um lote de linhas, na ordem de ReportRow (report.py).
  function load(view) {
    if (view.rows) return;
    view.rows = [];
    for (const batch of $$('template.profiles', view.section)) {
      for (const [user, display, stamp, iso, label] of JSON.parse(batch.content.textContent)) {
        view.rows.push({
          user, display, stamp, iso, label,
          key: user.replace(/[_.]/g, ''), name: display ? normalize(display) : ''
        });
      }
      batch.remove();
    }
    view.orders = ['az', 'za'];
    if (view.rows.some(row => row.stamp)) view.orders.unshift('newest', 'oldest');
    if (view.rows.some(row => row.name)) view.orders.push('name');
    view.order = view.orders[0];
  }

  function matches(view) {
    if (view.sorted !== view.order) {
      view.rows.sort(orders[view.order].compare);
      view.sorted = view.order;
      view.searched = null;
    }
    const query = normalize(view.query);
    if (view.searched !== query) {
      const onlyUser = query.startsWith('@');
      const term = query.replace(/^@/, '').trim();
      view.found = term
        ? view.rows.filter(row => row.user.includes(term) || (!onlyUser && row.name.includes(term)))
        : view.rows;
      view.searched = query;
    }
    return view.found;
  }

  // Linhas

  function createRow(row, kind) {
    const item = clone('row').firstElementChild;
    let user = $('.user', item);
    $('bdi', user).textContent = '@' + row.user;
    item.dataset.u = row.user;
    if (links) {
      user.href = 'https://www.instagram.com/' + encodeURIComponent(row.user) + '/';
    } else {
      const text = document.createElement('span');
      text.className = 'user';
      text.append(...user.childNodes);
      user.replaceWith(text);
      user = text;
      $('.i', item).remove();
    }
    if (row.display && kind === 'pendentes') {
      const name = document.createElement('small');
      name.textContent = row.display;
      user.append(name);
    }
    const detail = document.createElement('span');
    detail.className = 'detail';
    if (kind === 'amigos') {
      detail.textContent = row.display;
    } else if (row.stamp) {
      const time = document.createElement('time');
      time.dateTime = row.iso;
      time.dataset.prefix = kind === 'pendentes' ? 'enviado em' : 'desde';
      time.textContent = row.label + (kind === 'pendentes' ? ' · ' + row.iso.slice(11, 16) : '');
      detail.append(time);
    } else {
      detail.textContent = 'sem data';
    }
    user.after(detail);
    return item;
  }

  function clearRows(view) {
    cancelAnimationFrame(view.frame);
    view.page?.removeAttribute('aria-busy');
    view.page?.replaceChildren();
  }

  // Listas enormes entram aos poucos, para a página não travar. Uma nova busca cancela o resto.
  function showRows(view, rows, batch = 400) {
    clearRows(view);
    let next = 0;
    (function append() {
      const fragment = document.createDocumentFragment();
      for (const row of rows.slice(next, next += batch)) fragment.append(createRow(row, view.section.id));
      view.page.append(fragment);
      if (next < rows.length) {
        view.page.setAttribute('aria-busy', 'true');
        view.frame = requestAnimationFrame(append);
      } else {
        view.page.removeAttribute('aria-busy');
      }
    })();
  }

  // Controles

  const explorer = $('#explorer');
  const toolbar = $('.toolbar');
  const input = $('#query');
  const clear = $('#clear');
  const shortcut = $('#shortcut');
  const nothing = $('.nothing');
  const bottom = $('.bottom');
  const pagers = $$('.pager');
  for (const pager of pagers) pager.append(clone('pager'));
  $('.toolbar .range').setAttribute('aria-live', 'polite');

  const order = createSelect($('#order'), value => update({ order: value, start: 0 }));
  const size = createSelect($('#size'), value => {
    update({ size: value, start: value ? Math.floor(current.start / value) * value : 0 });
  });

  function update(changes) {
    Object.assign(current, changes);
    render();
  }

  function render() {
    const view = current;
    toolbar.hidden = !view.page;
    nothing.hidden = bottom.hidden = true;
    if (!view.page) return;
    const found = matches(view);
    const limit = view.size || Math.max(1, found.length);
    if (view.start >= found.length) view.start = Math.max(0, Math.ceil(found.length / limit) - 1) * limit;
    const end = Math.min(found.length, view.start + limit);
    showRows(view, found.slice(view.start, end));

    view.table.hidden = !found.length;
    nothing.hidden = !!found.length;
    clear.hidden = !view.query;
    shortcut.hidden = !!view.query;
    bottom.hidden = found.length <= PAGE;
    const paged = found.length > limit;
    for (const pager of pagers) {
      $('.range', pager).textContent = paged
        ? `${format(view.start + 1)}–${format(end)} de ${format(found.length)}`
        : found.length === 1 ? '1 perfil' : format(found.length) + ' perfis';
      const [back, forward] = $$('button', pager);
      back.hidden = forward.hidden = !paged;
      back.disabled = view.start === 0;
      forward.disabled = end === found.length;
    }
  }

  function choose(view) {
    if (view === current) return;
    if (current) clearRows(current);
    current = view;
    for (const other of views) {
      const selected = other === view;
      other.section.hidden = !selected;
      other.tab.setAttribute('aria-selected', String(selected));
      other.tab.tabIndex = selected ? 0 : -1;
    }
    load(view);
    if (view.page) {
      const hint = view.orders.includes('name') ? 'Buscar por nome ou @' : 'Buscar por @';
      input.value = view.query;
      input.placeholder = hint;
      input.setAttribute('aria-label', `${hint} em ${$('.tab-name', view.tab).textContent}`);
      order.set(view.orders.map(key => ({ value: key, label: orders[key].label })), view.order);
      size.set(sizes, view.size);
      order.host.hidden = view.rows.length < 2;
      size.host.hidden = view.rows.length <= PAGE;
    }
    render();
  }

  function toExplorer() {
    if (explorer.getBoundingClientRect().top < 0) explorer.scrollIntoView();
  }

  // Endereço: cada lista tem o seu (#sigo), e os botões voltar e avançar funcionam.

  function viewFromAddress() {
    return views.find(view => '#' + view.section.id === location.hash)
      || views.find(view => view.page) || views[0];
  }
  function open(view) {
    choose(view);
    const hash = '#' + view.section.id;
    if (location.hash === hash) return;
    try {
      history.pushState(null, '', hash);
    } catch {
      location.hash = hash; // Alguns visualizadores bloqueiam o histórico em arquivos locais.
    }
  }
  const followAddress = () => choose(viewFromAddress());
  addEventListener('popstate', followAddress);
  addEventListener('hashchange', followAddress);

  $('.tabs').setAttribute('role', 'tablist');
  views.forEach((view, index) => {
    view.tab.setAttribute('role', 'tab');
    view.section.setAttribute('role', 'tabpanel');
    if (!view.page) view.section.tabIndex = 0;
    view.tab.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      open(view);
    });
    view.tab.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const last = views.length - 1;
      const target = {
        ArrowRight: index === last ? 0 : index + 1, ArrowLeft: index ? index - 1 : last, Home: 0, End: last, ' ': index
      }[event.key];
      if (target === undefined) return;
      event.preventDefault();
      open(views[target]);
      views[target].tab.focus();
    });
  });

  // Busca, páginas e atalhos

  function clearSearch() {
    input.value = '';
    update({ query: '', start: 0 });
    input.focus();
  }
  input.addEventListener('input', () => update({ query: input.value, start: 0 }));
  clear.addEventListener('click', clearSearch);
  $('#reset').addEventListener('click', clearSearch);
  $('#to-top').addEventListener('click', () => {
    scrollTo(0, 0);
    $('h1').focus({ preventScroll: true });
  });
  for (const button of $$('[data-go]')) {
    button.addEventListener('click', () => {
      update({ start: Math.max(0, current.start + Number(button.dataset.go) * current.size) });
      const fromBottom = bottom.contains(button);
      if (fromBottom) toExplorer();
      if (fromBottom || button.disabled) {
        const [back, forward] = $$('.toolbar [data-go]');
        (button.dataset.go === '1' && !forward.disabled ? forward : back.disabled ? forward : back)
          .focus({ preventScroll: true });
      }
    });
  }
  document.addEventListener('keydown', event => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing || guide.open || toolbar.hidden) return;
    if (event.key === '/' && event.target !== input) {
      event.preventDefault();
      input.focus();
      input.select();
    } else if (event.key === 'Escape' && input.value) {
      event.preventDefault();
      clearSearch();
    }
  });

  // A impressão leva as quatro listas inteiras. Depois, a tela volta a ser como era.

  let printing = false;
  function setPrinting(enabled) {
    if (printing === enabled) return;
    printing = enabled;
    for (const view of views) {
      if (!view.page) continue;
      if (enabled) {
        load(view);
        showRows(view, view.rows, Infinity);
      } else {
        clearRows(view);
      }
    }
    if (!enabled) render();
  }
  addEventListener('beforeprint', () => setPrinting(true));
  addEventListener('afterprint', () => setPrinting(false));
  const printMedia = matchMedia('print');
  printMedia.addEventListener('change', event => setPrinting(event.matches));

  choose(viewFromAddress());
  setPrinting(printMedia.matches);
})();
