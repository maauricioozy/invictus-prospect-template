// Um navegador e um Supabase de mentira, para testar dentro do Node as partes do template_crm.html que guardam os dados.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const PAGINA = fs.readFileSync(path.join(__dirname, '..', 'template_crm.html'), 'utf8');
function trecho(de, ate) {
  const i = PAGINA.indexOf(`/* ========== ${de}`), f = PAGINA.indexOf(`/* ========== ${ate}`);
  assert.ok(i > 0 && f > i, `o template perdeu a marca de seção "${de}" ou "${ate}"`);
  return PAGINA.slice(i, f);
}
const MIOLO = `${trecho('1. Base', '3. Telas')}\n${trecho('5. Nuvem', '6. Avisos')}`;
const ESTADO_141 = JSON.parse(fs.readFileSync(path.join(__dirname, 'dados', 'estado-1.4.1.json'), 'utf8'));
const AGENCIA = 'Agência Exemplo';
const copia = v => JSON.parse(JSON.stringify(v));
const loja = (id, nome, mais = {}) => ({ id, nome, cidade: 'Vila Inventada', endereco_completo: `Rua das Amostras, ${id}0`, telefone: `(00) 90000-000${id}`, ...mais });
const LOJAS = [loja(1, 'Padaria Trigalume'), loja(2, 'Oficina Brumazul'), loja(3, 'Livraria Papeluna')];

/* O que o navegador guarda. Como nos de verdade, o limite é a soma de tudo, e trocar por algo menor sempre cabe.
   Dois CRMs abertos com o mesmo armazenamento são duas abas que se enxergam na hora. */
function armazenamento(chaves = {}, limite = Infinity, aoGravar) {
  const guarda = Object.defineProperties({}, { // só as chaves gravadas aparecem em Object.keys, como no navegador
    getItem: { value: k => (Object.hasOwn(guarda, k) ? guarda[k] : null) },
    setItem: { value: (k, v) => {
      const cresce = String(v).length - (Object.hasOwn(guarda, k) ? guarda[k].length : -k.length);
      if (guarda.recusa(k) || cresce > 0 && guarda.ocupado() + cresce > guarda.limite) throw new Error('QuotaExceededError');
      guarda[k] = String(v); aoGravar?.(k, guarda[k]);
    } },
    removeItem: { value: k => { if (Object.hasOwn(guarda, k)) { delete guarda[k]; aoGravar?.(k, null); } } },
    ocupado: { value: () => Object.entries(guarda).reduce((n, [k, v]) => n + k.length + v.length, 0) },
    limite: { value: limite, writable: true },
    recusa: { value: () => false, writable: true },
  });
  return Object.assign(guarda, chaves);
}

/* Abre o CRM. Relógio, armazenamento, espera e internet ficam na mão do teste.
   salvo: o que esta versão gravou. v1: o que uma versão 1 gravou. guarda: o armazenamento de outra aba. */
function abrir({ leads = [], salvo, v1, chaves = {}, guarda, agora = '2026-12-23T10:00:00', agencia = AGENCIA, gerado = '2026-12-23T08:00:00', demonstracao, nuvem, url = 'https://nuvem.example', chave = 'chave-publica-de-mentira-123456', limite } = {}) {
  let relogio = new Date(agora).getTime(), acertos = relogio, proximo = 1, janelaAberta = true;
  const esperas = new Map(), avisos = [], pedidos = [], janelas = [], copias = [], minha = `invictus_crm:${agencia}`;
  class Data extends Date { constructor(...a) { if (a.length) super(...a); else super(relogio); } static now() { return relogio; } }
  guarda ||= armazenamento(chaves, limite);
  if (salvo) guarda[minha] = JSON.stringify(salvo);
  if (v1) guarda.invictus_crm = JSON.stringify(v1);
  const ctx = vm.createContext({
    Date: Data, performance: { now: () => relogio - acertos }, localStorage: guarda, structuredClone, AbortSignal, console, URL,
    setTimeout: (f, ms = 0) => { esperas.set(proximo, { f, quando: relogio + ms }); return proximo++; }, clearTimeout: n => esperas.delete(n),
    document: { querySelector: () => ({}), querySelectorAll: () => [] },
    fetch: async (endereco, pedido) => {
      const p = { caminho: endereco.split('/rest/v1/')[1], metodo: pedido.method, cabecalhos: pedido.headers, corpo: pedido.body && JSON.parse(pedido.body) };
      pedidos.push(p);
      const { status = 200, corpo = [] } = await nuvem(p);
      return { ok: status < 300, status, text: async () => JSON.stringify(corpo) };
    },
    desenhar() {}, sumirAviso() {}, temaAtual: () => 'claro', convidarV1() {}, fecharJanela() {},
    abrirFicha: (...a) => janelas.push(['ficha', ...a]), janelaMotivo: id => janelas.push(['motivo', id]), janelaZerar: mudou => janelas.push(['zerar', !!mudou]), janelaZerados: () => janelas.push(['zerados']), janelaV1: mudou => janelas.push(['v1', !!mudou]), janelaAgencia: mudou => janelas.push(['agencia', !!mudou]),
    janelaRecado: (nome, texto) => janelas.push(['recado', texto]), janelaCom: () => janelaAberta, salvarCopia: () => copias.push(crm.ver('paraCopia()')),
    avisar: (texto, botoes = []) => avisos.push({ texto: texto.s ?? texto, botoes }),
  });
  const dados = { leads: copia(leads), gerado_em: gerado, demonstracao }, config = { supabaseUrl: nuvem ? url : '', supabaseAnonKey: nuvem ? chave : '', agencia, segmento: '', cidade: '' };
  const crm = {
    avisos, pedidos, janelas, copias, guarda, esperas,
    fazer: codigo => vm.runInContext(codigo, ctx),
    ver: codigo => { const v = vm.runInContext(`JSON.stringify(${codigo})`, ctx); return v === undefined ? undefined : JSON.parse(v); },
    salvo: (k = minha) => JSON.parse(guarda[k] ?? 'null'),
    r: id => crm.ver(`reg(${JSON.stringify(String(id))})`),
    estado: id => crm.ver(`soEstado(reg(${JSON.stringify(String(id))}))`),
    nota: (id, texto) => crm.fazer(`mudar(${JSON.stringify(String(id))}, r => r.notes.unshift({ t: Date.now(), text: ${JSON.stringify(texto)}, type: 'note', msg: ${JSON.stringify(texto)} }), 'Nota salva.')`),
    notas: id => crm.r(id).notes.map(n => n.text),
    trazerV1: quais => crm.fazer(`decidirV1(daV1().map(parV1)${quais ? `.filter(${quais})` : ''})`), // como quem marcou estas e apertou Trazer
    lances: () => Object.keys(guarda).filter(k => k.startsWith('invictus_lance:')).sort(),
    daEmpresa: nome => crm.ver(`EMPRESAS.filter(l => l.nome === ${JSON.stringify(nome)}).map(l => ({ ...reg(l.id), id: l.id, antes: !!l.antes }))`),
    emAndamento: () => crm.ver('comAndamento().map(l => l.nome)'),
    aviso: () => avisos.at(-1)?.texto,
    desfazer: () => avisos.at(-1).botoes.find(b => b.nome === 'Desfazer').acao(),
    fecharJanela: () => { janelaAberta = false; },
    acertarRelogio: ms => { relogio += ms; acertos += ms; for (const e of esperas.values()) e.quando += ms; }, // alguém mexeu no relógio do computador, e as esperas não dependem dele
    async passar(ms) { // adianta o relógio e roda o que estava marcado
      const ate = relogio + ms;
      for (let vez; (vez = [...esperas].filter(([, e]) => e.quando <= ate).sort((a, b) => a[1].quando - b[1].quando)[0]);) { esperas.delete(vez[0]); relogio = Math.max(relogio, vez[1].quando); await vez[1].f(); }
      relogio = ate;
    },
  };
  vm.runInContext(`'use strict'; const LEADS = ${JSON.stringify(dados)}; const CRM_CONFIG = ${JSON.stringify(config)};\n${MIOLO}\nabrir();`, ctx, { filename: 'template_crm.html' });
  return crm;
}

/* No Chrome e no Safari cada aba tem a sua cópia do que está guardado, e o recado de uma para a outra leva um instante.
   Aqui é o teste que decide quando cada recado anda, e quando uma aba fecha. */
function navegador(opcoes) {
  const guardado = armazenamento(), abas = [], por = (onde, { k, v }) => { if (v === null) delete onde[k]; else onde[k] = v; };
  const eu = {
    guardado, abas,
    aba(mais) {
      const a = { saindo: [], chegando: [], porVoltar: {} };
      a.guarda = armazenamento({ ...guardado }, Infinity, (k, v) => { a.porVoltar[k] = (a.porVoltar[k] || 0) + 1; a.saindo.push({ de: a, k, v }); });
      a.crm = abrir({ ...opcoes, ...mais, guarda: a.guarda });
      abas.push(a);
      return a;
    },
    sair(a) { const m = a.saindo.shift(); if (m) { por(guardado, m); for (const b of abas) b.chegando.push(m); } return !!m; },
    chegar(a) { // enquanto a gravação da própria aba não volta, o que vem das outras para aquela mesma chave não entra na cópia dela
      const m = a.chegando.shift();
      if (m?.de === a) a.porVoltar[m.k]--;
      else if (m) { if (!a.porVoltar[m.k]) por(a.guarda, m); a.crm.fazer('atualizar()'); }
      return !!m;
    },
    fechar(a) { while (eu.sair(a)); abas.splice(abas.indexOf(a), 1); }, // o que ela já gravou chega ao navegador; o que vinha das outras, ela não vê mais
    assentar() { for (let n = 0; abas.some(a => eu.sair(a) || eu.chegar(a)); n++) assert.ok(n < 9999, 'as abas não param de gravar uma por cima da outra'); },
  };
  return eu;
}
const sorteio = semente => { let x = semente * 7919; return n => (x = (x * 48271) % 2147483647) % n; }; // sempre a mesma sequência para a mesma semente

/* Um Supabase de mentira, com o que importa do verdadeiro: devolve só as colunas pedidas, no máximo mil linhas,
   muda updated_at a cada gravação, põe hora nas datas e devolve as chaves do JSON em outra ordem.
   antes e depois rodam em volta de cada pedido, para o teste atrasar, falhar ou gravar no meio. */
const VAZIA = { updated_at: '2026-12-22T12:00:00.000001+00:00', novo_nesta_rodada: false, cidade: null, endereco_completo: null, cnpj: null, telefone: null, whatsapp_numero: null, maps_url: null, status: 'novo', notes: [], activity: [], followup_num: 0, proximo_passo_em: null, proximo_passo_tipo: null, proximo_passo_nota: null, motivo_perda: null, outreach_state: {} };
const jsonb = v => Array.isArray(v) ? v.map(jsonb) : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).sort(([a], [b]) => a.length - b.length || (a < b ? -1 : 1)).map(([k, x]) => [k, jsonb(x)])) : v;
function nuvemFalsa(linhas = [], mais = {}) {
  let hora = Date.parse('2026-12-23T12:00:00Z');
  const confere = {
    eq: (tem, quer) => String(tem) === quer, gt: (tem, quer, campo) => campo === 'updated_at' ? Date.parse(tem) > Date.parse(quer) : tem > quer,
    is: (tem, quer) => quer === 'null' && tem == null, in: (tem, quer) => quer.slice(1, -1).split(',').includes(tem),
  };
  const eu = {
    fora: false, status: 0, gravaNada: false, esconde: null, antes: null, depois: null,
    linhas: linhas.map((l, i) => ({ ...VAZIA, agencia: AGENCIA, ...copia(l), id: l.linha || `linha-${i + 1}` })),
    da: nome => eu.linhas.find(l => l.nome === nome),
    gravar(l, corpo) { Object.assign(l, jsonb(copia(corpo)), corpo.proximo_passo_em && { proximo_passo_em: `${corpo.proximo_passo_em}T00:00:00+00:00` }, { updated_at: new Date(hora += 1000).toISOString().replace('Z', '123+00:00') }); },
    async responder(p) {
      await eu.antes?.(p);
      if (eu.fora) throw new TypeError('Failed to fetch');
      if (eu.status) return { status: eu.status };
      const q = new URLSearchParams(p.caminho.split('?')[1]), { select, order, limit = '1000', ...filtros } = Object.fromEntries(q);
      const achou = eu.linhas.filter(l => Object.entries(filtros).every(([campo, v]) => { const [, qual, quer] = /^(\w+)\.(.*)$/s.exec(v); return confere[qual](l[campo], quer, campo); }))
        .sort((a, b) => (a.id < b.id ? -1 : 1)).slice(0, Math.min(1000, Number(limit)));
      if (p.metodo === 'PATCH' && !eu.gravaNada) for (const l of achou) eu.gravar(l, p.corpo);
      const corpo = p.metodo === 'PATCH' && eu.gravaNada ? [] : copia(achou).map(l => Object.fromEntries((select === '*' ? Object.keys(l) : select.split(',')).filter(c => c !== eu.esconde).map(c => [c, l[c] ?? null])));
      await eu.depois?.(p);
      return { corpo };
    },
    ...mais,
  };
  return eu;
}
const comNuvem = (falsa, mais = {}) => abrir({ leads: LOJAS, nuvem: p => falsa.responder(p), ...mais });

module.exports = { abrir, armazenamento, comNuvem, copia, loja, navegador, nuvemFalsa, sorteio, AGENCIA, ESTADO_141, LOJAS };
