// Testes do CRM sem navegador: roda dentro do Node as partes do template_crm.html que guardam os dados.
// Uso, na raiz do projeto: node --test tests/crm.test.js
'use strict';
const test = require('node:test');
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
const copia = v => JSON.parse(JSON.stringify(v));

/* Abre o CRM num navegador de mentira. Relógio, armazenamento, espera e internet ficam na mão do teste. */
function abrir({ leads = [], salvo, chaves = {}, agora = '2026-12-23T10:00:00', agencia = 'Agência Exemplo', gerado = '2026-12-23T08:00:00', demonstracao, nuvem, chave = 'chave-publica-de-mentira-123456', limite = Infinity } = {}) {
  let relogio = new Date(agora).getTime(), proximo = 1;
  const esperas = new Map(), avisos = [], pedidos = [], janelas = [];
  class Data extends Date { constructor(...a) { if (a.length) super(...a); else super(relogio); } static now() { return relogio; } }
  const loja = Object.defineProperties({}, { // só as chaves gravadas aparecem em Object.keys, como no navegador
    getItem: { value: k => (Object.hasOwn(loja, k) ? loja[k] : null) },
    setItem: { value: (k, v) => { if (String(v).length > limite) throw new Error('QuotaExceededError'); loja[k] = String(v); } },
    removeItem: { value: k => { delete loja[k]; } },
  });
  for (const [k, v] of Object.entries(chaves)) loja[k] = v;
  if (salvo) loja.invictus_crm = JSON.stringify(salvo);
  const ctx = vm.createContext({
    Date: Data, localStorage: loja, structuredClone, AbortSignal, console, URL,
    setTimeout: (f, ms = 0) => { esperas.set(proximo, { f, quando: relogio + ms }); return proximo++; }, clearTimeout: n => esperas.delete(n),
    document: { querySelector: () => ({}), querySelectorAll: () => [] },
    fetch: async (url, pedido) => {
      const p = { caminho: url.split('/rest/v1/')[1], metodo: pedido.method, cabecalhos: pedido.headers, corpo: pedido.body && JSON.parse(pedido.body) };
      pedidos.push(p);
      const { status = 200, corpo = [] } = await nuvem(p);
      return { ok: status < 300, status, text: async () => JSON.stringify(corpo) };
    },
    desenhar() {}, sumirAviso() {}, temaAtual: () => 'claro', abrirFicha: (...a) => janelas.push(['ficha', ...a]), janelaMotivo: id => janelas.push(['motivo', id]),
    avisar: (texto, botoes = []) => avisos.push({ texto, botoes }),
  });
  const dados = { leads: copia(leads), gerado_em: gerado, demonstracao }, config = { supabaseUrl: nuvem ? 'https://nuvem.example' : '', supabaseAnonKey: nuvem ? chave : '', agencia, segmento: '', cidade: '' };
  vm.runInContext(`'use strict'; const LEADS = ${JSON.stringify(dados)}; const CRM_CONFIG = ${JSON.stringify(config)};\n${MIOLO}`, ctx, { filename: 'template_crm.html' });
  const crm = {
    avisos, pedidos, janelas, loja, esperas,
    fazer: codigo => vm.runInContext(codigo, ctx),
    ver: codigo => { const v = vm.runInContext(`JSON.stringify(${codigo})`, ctx); return v === undefined ? undefined : JSON.parse(v); },
    salvo: (k = 'invictus_crm') => JSON.parse(loja[k] ?? 'null'),
    r: id => crm.ver(`reg(${JSON.stringify(String(id))})`),
    daEmpresa: nome => crm.ver(`EMPRESAS.filter(l => l.nome === ${JSON.stringify(nome)}).map(l => ({ id: l.id, antes: !!l.antes, ...reg(l.id) }))`),
    desfazer: () => avisos.at(-1).botoes.find(b => b.nome === 'Desfazer').acao(),
    async passar(ms) { // adianta o relógio e roda o que estava marcado
      const ate = relogio + ms;
      for (let vez; (vez = [...esperas].filter(([, e]) => e.quando <= ate).sort((a, b) => a[1].quando - b[1].quando)[0]);) { esperas.delete(vez[0]); relogio = Math.max(relogio, vez[1].quando); await vez[1].f(); }
      relogio = ate;
    },
  };
  return crm;
}

const loja = (id, nome, mais = {}) => ({ id, nome, cidade: 'Vila Inventada', endereco_completo: `Rua das Amostras, ${id}0`, telefone: `(00) 90000-000${id}`, ...mais });
const LOJAS = [loja(1, 'Padaria Trigalume'), loja(2, 'Oficina Brumazul'), loja(3, 'Livraria Papeluna')];

/* ---------- Quem já usa não perde nada ---------- */
test('abre o que a versão 1.4.1 gravou, sem perder etapa, nota, data nem rascunho', () => {
  const crm = abrir({ leads: ESTADO_141.leads, salvo: ESTADO_141.invictus_crm });
  for (const [id, era] of Object.entries(ESTADO_141.invictus_crm.leads)) {
    const ficou = crm.r(id);
    assert.equal(ficou.status, era.status, `etapa da empresa ${id}`);
    assert.deepEqual(ficou.notes, era.notes, `notas da empresa ${id}`);
    assert.deepEqual(ficou.activity, era.activity, `atividade da empresa ${id}`);
    for (const campo of ['proximo_passo_em', 'proximo_passo_tipo', 'proximo_passo_nota', 'motivo_perda']) assert.equal(ficou[campo], era[campo] || '', `${campo} da empresa ${id}`);
    assert.equal(ficou.followup_num, era.followup_num || 0);
    assert.deepEqual(ficou.outreach_state, era.outreach_state || {});
  }
  assert.equal(crm.salvo().theme, ESTADO_141.invictus_crm.theme);
  assert.ok(Object.values(crm.salvo().leads).every(r => r.quem && r.empresa), 'já na primeira abertura cada registro passa a dizer de quem é');
});

test('a busca seguinte recomeça os números, e cada conversa continua na empresa certa', () => {
  const antes = abrir({ leads: ESTADO_141.leads, salvo: ESTADO_141.invictus_crm }), busca = copia(ESTADO_141.leads).reverse().map((l, i) => ({ ...l, id: i + 1 }));
  const crm = abrir({ leads: busca, salvo: antes.salvo() });
  for (const l of ESTADO_141.leads) {
    const [ficou, ...mais] = crm.daEmpresa(l.nome);
    assert.equal(mais.length, 0, `${l.nome} não pode aparecer duas vezes`);
    assert.equal(ficou.status, ESTADO_141.invictus_crm.leads[l.id].status, l.nome);
    assert.equal(ficou.notes.length, ESTADO_141.invictus_crm.leads[l.id].notes.length, l.nome);
  }
});

test('empresa que não veio na busca nova continua no CRM, com a conversa inteira', () => {
  const antes = abrir({ leads: LOJAS });
  antes.fazer("mover('2', 'respondeu')");
  const crm = abrir({ leads: [loja(1, 'Cafeteria Grãoluar')], salvo: antes.salvo() }), [oficina] = crm.daEmpresa('Oficina Brumazul');
  assert.equal(oficina.status, 'respondeu');
  assert.equal(oficina.antes, true);
  assert.deepEqual(crm.daEmpresa('Padaria Trigalume'), [], 'quem não tinha conversa sai junto com a busca');
  const depois = abrir({ leads: LOJAS, salvo: crm.salvo() });
  assert.deepEqual(depois.daEmpresa('Oficina Brumazul').map(r => [r.id, r.status, r.antes]), [['2', 'respondeu', false]], 'voltou na busca: é a mesma, sem cópia');
});

test('página gerada vazia não apaga o que já estava salvo', () => {
  const antes = abrir({ leads: LOJAS });
  antes.fazer("mover('1', 'ganhou')");
  const vazia = abrir({ salvo: antes.salvo() });
  vazia.fazer('gravar()');
  assert.equal(abrir({ leads: LOJAS, salvo: vazia.salvo() }).r(1).status, 'ganhou');
  const daVersao1 = abrir({ salvo: ESTADO_141.invictus_crm });
  daVersao1.fazer('gravar()');
  assert.equal(Object.keys(daVersao1.salvo().leads).length + daVersao1.salvo().guardados.length > 0, true);
});

test('lê a chave das versões até a 1.3.2 e não mexe nela', () => {
  const antigo = JSON.stringify({ leads: { 1: { status: 'respondeu', notes: [], activity: [] } }, theme: 'dark' });
  const crm = abrir({ leads: LOJAS, chaves: { exemplo_crm_bh_2026_04_22: antigo } });
  assert.equal(crm.r(1).status, 'respondeu');
  assert.equal(crm.loja.exemplo_crm_bh_2026_04_22, antigo);
  assert.equal(crm.salvo().leads[1].status, 'respondeu');
});

test('o que não dá para ler fica guardado à parte, e o CRM abre assim mesmo', () => {
  const crm = abrir({ leads: LOJAS, chaves: { invictus_crm: '{"leads": {"1": {"sta' } });
  assert.equal(crm.r(1).status, 'novo');
  assert.equal(crm.loja.invictus_crm_ilegivel, '{"leads": {"1": {"sta');
});

test('dado estranho não derruba a tela', () => {
  const crm = abrir({
    leads: [loja(1, '???', { rapport_humano: 'veio como texto', gancho_dor: null, instagram: 'texto', socios_cnpj: {} }), loja(1, 'Número repetido'), { nome: 'Só o nome' }],
    salvo: { leads: { 1: { status: 'etapa-que-nao-existe', notes: ['texto solto', { t: 'x', text: 7 }], activity: null, followup_num: '2', proximo_passo_em: 'ontem', outreach_state: 'x' } } },
  });
  assert.deepEqual(crm.ver('EMPRESAS.map(l => l.nome)'), ['Empresa sem nome', 'Número repetido', 'Só o nome']);
  assert.equal(new Set(crm.ver('EMPRESAS.map(l => l.id)')).size, 3);
  const r = crm.r(1);
  assert.deepEqual([r.status, r.notes, r.activity, r.followup_num, r.proximo_passo_em, r.outreach_state], ['novo', [{ t: 0, text: '7' }], [], 2, '', {}]);
  assert.deepEqual(crm.ver('EMPRESAS[0].rapport_humano'), ['veio como texto']);
});

/* ---------- Quem é quem ---------- */
test('mesmo nome em endereços diferentes são duas empresas, e o mesmo CNPJ em dois pontos do Maps também', () => {
  const rede = [loja(1, 'Ótica Lumirante', { endereco_completo: 'Rua A, 1' }), loja(2, 'Ótica Lumirante', { endereco_completo: 'Rua B, 2' }),
    loja(3, 'Café Um', { cnpj: '9'.repeat(14), maps_url: 'https://maps.example/?cid=111', endereco_completo: '' }), loja(4, 'Café Dois', { cnpj: '9'.repeat(14), maps_url: 'https://maps.example/?cid=222', endereco_completo: '' })];
  const antes = abrir({ leads: rede });
  antes.fazer("mover('2', 'proposta'); mover('4', 'ganhou')");
  const crm = abrir({ leads: [rede[3], rede[1], rede[0], rede[2]].map((l, i) => ({ ...l, id: i + 1 })), salvo: antes.salvo() });
  assert.deepEqual(crm.ver('EMPRESAS.map(l => [l.endereco_completo || l.nome, reg(l.id).status])'), [['Café Dois', 'ganhou'], ['Rua B, 2', 'proposta'], ['Rua A, 1', 'novo'], ['Café Um', 'novo']]);
});

test('o telefone só decide quando não há dúvida', () => {
  const fone = { telefone: '(00) 98888-7777', endereco_completo: '' };
  const antes = abrir({ leads: [loja(1, 'Barbearia Navalhume', fone)] });
  antes.fazer("mover('1', 'respondeu')");
  assert.equal(abrir({ leads: [loja(5, 'Navalhume Barbeiros', fone)], salvo: antes.salvo() }).r(5).status, 'respondeu');
  const duas = abrir({ leads: [loja(5, 'Navalhume Barbeiros', fone), loja(6, 'Outra Loja', fone)], salvo: antes.salvo() });
  assert.deepEqual([duas.r(5).status, duas.r(6).status], ['novo', 'novo']);
  assert.equal(duas.daEmpresa('Barbearia Navalhume')[0].status, 'respondeu', 'na dúvida, a conversa fica na empresa antiga');
  const dono = { telefone: '(00) 97777-6666' }, padaria = abrir({ leads: [loja(1, 'Padaria Trigalume', dono)] });
  padaria.fazer("mover('1', 'ganhou')");
  assert.equal(abrir({ leads: [loja(8, 'Cafeteria Grãoluar', dono)], salvo: padaria.salvo() }).r(8).status, 'novo', 'outra loja do mesmo dono não herda a conversa');
});

test('andamento salvo com outra agência não se mistura sem perguntar', () => {
  const antes = abrir({ leads: LOJAS, agencia: 'Agência Antiga' });
  antes.fazer("mover('1', 'ganhou')");
  const crm = abrir({ leads: LOJAS, salvo: antes.salvo(), agencia: 'Agência Nova' });
  assert.equal(crm.r(1).status, 'novo');
  assert.deepEqual(crm.ver('deOutraAgencia'), { nome: 'Agência Antiga', quantas: 1 });
  crm.fazer("mover('2', 'abordado')");
  assert.equal(abrir({ leads: LOJAS, salvo: crm.salvo(), agencia: 'Agência Antiga' }).r(1).status, 'ganhou', 'o da outra agência continua guardado');
});

/* ---------- O dia de trabalho ---------- */
test('abordar marca o primeiro retorno para amanhã, e o terceiro follow-up encerra', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'abordado')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo], ['2026-12-24', 'Follow-up 1']);
  crm.fazer("registrarFollowup('1')");
  assert.deepEqual([crm.r(1).followup_num, crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo], [1, '2026-12-25', 'Follow-up 2']);
  crm.fazer("registrarFollowup('1'); registrarFollowup('1')");
  assert.deepEqual([crm.r(1).status, crm.r(1).followup_num, crm.r(1).proximo_passo_em], ['sem_resposta', 3, '']);
  crm.fazer("registrarFollowup('1')");
  assert.equal(crm.r(1).followup_num, 3);
  assert.deepEqual(crm.r(1).activity.map(a => a.msg), ['Movido de Abordado para Sem resposta', 'Follow-up 3 registrado', 'Follow-up 2 registrado', 'Follow-up 1 registrado', 'Movido de Novo para Abordado']);
});

test('agendado e proposta mantêm o combinado; as outras etapas limpam', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("guardarPasso('1', '2026-12-28', ' Reunião ', 'levar proposta'); mover('1', 'agendado'); mover('1', 'proposta')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo, crm.r(1).proximo_passo_nota], ['2026-12-28', 'Reunião', 'levar proposta']);
  crm.fazer("mover('1', 'ganhou')");
  assert.deepEqual([crm.r(1).proximo_passo_em, crm.r(1).proximo_passo_tipo, crm.r(1).proximo_passo_nota], ['', '', '']);
});

test('perder pede o motivo antes de mover, e sair de Perdeu limpa o motivo', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'perdeu')");
  assert.equal(crm.r(1).status, 'novo');
  assert.deepEqual(crm.janelas, [['motivo', '1']]);
  crm.fazer("mover('1', 'perdeu', 'Sem orçamento')");
  assert.deepEqual([crm.r(1).status, crm.r(1).motivo_perda, crm.r(1).activity[0].msg], ['perdeu', 'Sem orçamento', 'Motivo da perda: Sem orçamento']);
  crm.fazer("mover('1', 'respondeu')");
  assert.equal(crm.r(1).motivo_perda, '');
});

test('desfazer devolve tudo como estava', () => {
  const crm = abrir({ leads: ESTADO_141.leads, salvo: ESTADO_141.invictus_crm }), limpo = r => { const { mexido, ...resto } = r; return resto; };
  for (const acao of ["mover('4', 'ganhou')", "registrarFollowup('4')", "adiar('4', 1)", "concluirPasso('4')", "mover('9', 'respondeu')"]) {
    const antes = [limpo(crm.r(4)), limpo(crm.r(9))];
    crm.fazer(acao);
    assert.notDeepEqual([limpo(crm.r(4)), limpo(crm.r(9))], antes, acao);
    crm.desfazer();
    assert.deepEqual([limpo(crm.r(4)), limpo(crm.r(9))], antes, `desfazer ${acao}`);
  }
});

test('abrir o WhatsApp não muda a etapa sozinho: pergunta antes', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("abriuZap('1')");
  assert.equal(crm.r(1).status, 'novo');
  crm.avisos.at(-1).botoes[0].acao();
  assert.equal(crm.r(1).status, 'abordado');
});

test('Hoje junta os atrasados, e adiar não conta como resolvida', () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("guardarPasso('1', '2026-12-20', 'Ligar', ''); guardarPasso('2', '2026-12-23', 'Ligar', ''); guardarPasso('3', '2026-12-24', 'Ligar', '')");
  assert.deepEqual(crm.ver('filaDeHoje().map(l => l.id)'), ['1', '2']);
  crm.fazer("adiar('1', 1)");
  assert.deepEqual([crm.ver('filaDeHoje().map(l => l.id)'), crm.ver('feitasHoje().length'), crm.r(1).proximo_passo_em], [['2'], 0, '2026-12-24']);
});

/* ---------- Guardar ---------- */
test('sem espaço para tudo, guarda ao menos etapas e notas, e avisa quando nem isso cabe', () => {
  const leads = [loja(1, 'Padaria Trigalume', { proposta_valor: 'x'.repeat(5000) })];
  const apertado = abrir({ leads, limite: 3000 });
  apertado.fazer("mover('1', 'respondeu')");
  assert.equal(apertado.salvo().leads[1].status, 'respondeu');
  assert.equal(apertado.salvo().leads[1].empresa, undefined);
  assert.equal(apertado.ver('semGravar'), false);
  const cheio = abrir({ leads, limite: 10 });
  cheio.fazer("mover('1', 'respondeu')");
  assert.equal(cheio.ver('semGravar'), true);
  assert.equal(cheio.r(1).status, 'respondeu', 'segue valendo na tela');
});

test('duas abas abertas: a mudança de uma não apaga a da outra', () => {
  const uma = abrir({ leads: LOJAS });
  uma.fazer("mover('1', 'abordado')");
  const outra = abrir({ leads: LOJAS, salvo: uma.salvo() });
  outra.fazer("mover('2', 'ganhou')");
  uma.loja.invictus_crm = outra.loja.invictus_crm; // é o mesmo navegador
  uma.fazer("mover('3', 'respondeu')");
  assert.deepEqual(Object.values(uma.salvo().leads).map(r => r.status), ['abordado', 'ganhou', 'respondeu']);
});

test('a demonstração anda com o calendário e não toca nos dados de verdade', () => {
  const leads = [loja(1, 'Padaria Trigalume', { status: 'abordado', proximo_passo_em: '2026-06-11', activity: [{ t: new Date('2026-06-09T09:00:00').getTime(), type: 'status', msg: 'Movido de Novo para Abordado' }] })];
  const salvo = { leads: { 1: { status: 'ganhou' } } };
  const crm = abrir({ leads, demonstracao: true, gerado: '2026-06-10T08:00:00', salvo });
  assert.equal(crm.r(1).proximo_passo_em, '2026-12-24', 'um dia depois do dia em que se abre');
  assert.equal(new Date(crm.r(1).activity[0].t).getDate(), 22);
  crm.fazer("mover('1', 'respondeu')");
  assert.deepEqual(crm.salvo(), salvo);
  assert.equal(crm.salvo('invictus_crm_demonstracao').leads[1].status, 'respondeu');
});

test('copiar tudo, zerar e abrir a cópia traz o andamento de volta', () => {
  const crm = abrir({ leads: ESTADO_141.leads, salvo: ESTADO_141.invictus_crm }), guardada = crm.ver('paraGravar()');
  crm.fazer('trocar({})');
  assert.equal(crm.ver('EMPRESAS.every(l => !temAndamento(reg(l.id)))'), true);
  crm.fazer(`trocar(${JSON.stringify(guardada)})`);
  for (const [id, era] of Object.entries(ESTADO_141.invictus_crm.leads)) assert.equal(crm.r(id).status, era.status);
});

/* ---------- Texto que vem da internet ---------- */
test('texto raspado não vira marcação nem link perigoso', () => {
  const crm = abrir();
  assert.equal(crm.fazer("html`<p title=\"${'\"><script>'}\">${'<b>a</b>'}${false}${null}${['x', html`<i>y</i>`]}</p>`.s"), '<p title="&quot;&gt;&lt;script&gt;">&lt;b&gt;a&lt;/b&gt;x<i>y</i></p>');
  const casos = { 'https://exemplo.test/a?b=1': 'https://exemplo.test/a?b=1', 'exemplo.test/a': 'https://exemplo.test/a', 'javascript:alert(1)': '', 'data:text/html,x': '', ' JaVaScRiPt:alert(1)': '', 'sem site': '', '': '' };
  for (const [veio, sai] of Object.entries(casos)) assert.equal(crm.ver(`endereco(${JSON.stringify(veio)})`), sai, veio);
});

test('o link do WhatsApp ganha o 55 quando falta e some quando o número não serve', () => {
  const crm = abrir(), zap = l => crm.ver(`zap(${JSON.stringify(l)}, 'Oi, tudo bem?')`);
  assert.equal(zap({ whatsapp_numero: '(00) 90000-0001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_numero: '5500900000001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_wa_me: 'https://wa.me/5500900000001' }), 'https://wa.me/5500900000001?text=Oi%2C%20tudo%20bem%3F');
  assert.equal(zap({ whatsapp_numero: '1234' }), '');
});

/* ---------- As fachadas ---------- */
test('cada ramo ganha o desenho certo na fachada', () => {
  const crm = abrir(), desenho = nome => crm.ver(`insigniaDe(${JSON.stringify(nome)}) || ''`);
  const iguais = [['Floricultura Folhastro', 'Jardinagem Verde'], ['Padaria Trigalume', 'Panificadora Sol'], ['Oficina Brumazul', 'Mecânica Boa'], ['Clínica de Pneumologia', 'Farmácia Central', 'Ortopedia Passo Firme'], ['Ateliê de Cerâmica', 'Olaria Barro'], ['Escola de Música Solfejar', 'Violão e Cia']];
  for (const [um, ...outros] of iguais) { assert.ok(desenho(um), um); for (const outro of outros) assert.equal(desenho(outro), desenho(um), `${outro} como ${um}`); }
  for (const nome of ['Consultoria Horizonte', 'Automação Predial Alfa', 'Motorista Particular Sousa', 'Engenho Digital', 'Livre Expressão']) assert.equal(desenho(nome), '', `${nome} não tem desenho próprio`);
  for (const [um, outro] of [['Clínica de Pneumologia', 'Pneus Rodabem'], ['Florianópolis Turismo', 'Floricultura Folhastro']]) assert.notEqual(desenho(um), desenho(outro), `${um} não é ${outro}`);
});

test('a mesma empresa tem sempre a mesma fachada, e a sem nome não ganha letreiro', () => {
  const crm = abrir();
  assert.deepEqual(crm.ver("planta('Padaria Trigalume')"), abrir().ver("planta('Padaria Trigalume')"));
  assert.equal(crm.ver("letreiro('Padaria Trigalume')"), 'Trigalume');
  assert.equal(crm.ver('letreiro(SEM_NOME)'), '');
});

/* ---------- Nuvem (Supabase de mentira) ---------- */
function nuvemFalsa(linhas, { fora = false, status, gravaNada = false } = {}) {
  const eu = { linhas: linhas.map((l, i) => ({ id: `linha-${i + 1}`, agencia: 'Agência Exemplo', updated_at: '2026-12-22T12:00:00+00:00', status: 'novo', notes: [], activity: [], followup_num: 0, outreach_state: {}, novo_nesta_rodada: false, ...l })), fora, status, gravaNada };
  eu.responder = ({ caminho, metodo, corpo }) => {
    if (eu.fora) throw new TypeError('Failed to fetch');
    if (eu.status) return { status: eu.status };
    const q = new URLSearchParams(caminho.split('?')[1]), id = q.get('id');
    let achou = eu.linhas.filter(l => (!q.get('agencia') || `eq.${l.agencia}` === q.get('agencia')) && (!id || (id.startsWith('eq.') ? id === `eq.${l.id}` : id.slice(4, -1).split(',').includes(l.id))));
    if (q.get('updated_at')) achou = achou.filter(l => Date.parse(l.updated_at) > Date.parse(q.get('updated_at').slice(3)));
    if (metodo === 'PATCH') { if (eu.gravaNada) return { corpo: [] }; for (const l of achou) Object.assign(l, corpo, { updated_at: '2026-12-23T15:00:00+00:00' }); }
    return { corpo: copia(achou.slice(Number(q.get('offset') || 0)).slice(0, 1000)) };
  };
  return eu;
}
const comNuvem = (falsa, mais = {}) => abrir({ leads: LOJAS, nuvem: p => falsa.responder(p), ...mais });

test('nuvem: liga cada linha à empresa certa, traz a etapa de lá e grava só o que mudou', async () => {
  const falsa = nuvemFalsa([{ ...LOJAS[2], id: undefined }, { ...LOJAS[0], id: undefined, status: 'respondeu', notes: [{ t: 5, text: 'de outro computador' }] }].map((l, i) => ({ ...l, id: `linha-${i + 1}` })));
  const crm = comNuvem(falsa);
  await crm.fazer('sincronizar()');
  assert.deepEqual([crm.r(1).status, crm.r(1).notes[0].text, crm.r(3).status], ['respondeu', 'de outro computador', 'novo']);
  assert.equal(crm.pedidos.filter(p => p.metodo === 'PATCH').length, 0, 'só ler não grava nada');
  crm.fazer("mover('3', 'agendado')");
  await crm.passar(1500);
  assert.equal(falsa.linhas[0].status, 'agendado');
  assert.equal(falsa.linhas[0].proximo_passo_em, null);
  assert.equal(crm.r(3).subir, undefined);
  assert.equal(falsa.linhas[1].status, 'respondeu');
  assert.deepEqual(crm.ver('situacaoDaNuvem()'), { classe: '', texto: 'Salvo na nuvem' });
});

test('nuvem: notas dos dois lados se somam, e o que foi desfeito não volta', async () => {
  const falsa = nuvemFalsa([{ ...LOJAS[0], id: 'linha-1', notes: [{ t: 5, text: 'de lá' }] }]), crm = comNuvem(falsa);
  await crm.fazer('sincronizar()');
  falsa.linhas[0].notes.unshift({ t: 9, text: 'de lá, depois' });
  crm.fazer("mudar('1', r => r.notes.unshift({ t: Date.now(), text: 'daqui', type: 'note', msg: 'daqui' }), 'Nota salva.')");
  await crm.passar(1500);
  assert.deepEqual(falsa.linhas[0].notes.map(n => n.text), ['daqui', 'de lá, depois', 'de lá']);
  crm.desfazer();
  await crm.passar(1500);
  assert.deepEqual(falsa.linhas[0].notes.map(n => n.text), ['de lá, depois', 'de lá']);
});

test('nuvem: sem conexão guarda aqui, avisa quantas faltam e envia quando volta', async () => {
  const falsa = nuvemFalsa([{ ...LOJAS[0], id: 'linha-1' }]), crm = comNuvem(falsa);
  await crm.fazer('sincronizar()');
  falsa.fora = true;
  crm.fazer("mover('1', 'ganhou')");
  await crm.passar(1500);
  assert.deepEqual(crm.ver('situacaoDaNuvem()'), { classe: 'falha', texto: '1 mudança por enviar' });
  assert.equal(crm.salvo().leads[1].status, 'ganhou');
  assert.equal(falsa.linhas[0].status, 'novo');
  const reaberto = comNuvem(falsa, { salvo: crm.salvo() }); // fechou a página antes de a conexão voltar
  falsa.fora = false;
  await reaberto.fazer('sincronizar()');
  assert.equal(falsa.linhas[0].status, 'ganhou');
});

test('nuvem: se ela deixa ler e não deixa gravar, diz isso em vez de fingir que salvou', async () => {
  const falsa = nuvemFalsa([{ ...LOJAS[0], id: 'linha-1' }], { gravaNada: true }), crm = comNuvem(falsa);
  await crm.fazer('sincronizar()');
  crm.fazer("mover('1', 'ganhou')");
  await crm.passar(1500);
  assert.match(crm.ver('nuvem.erro'), /não deixou gravar/);
  assert.equal(crm.r(1).subir, true);
  const recusa = comNuvem(nuvemFalsa([], { status: 401 }));
  await recusa.fazer('sincronizar()');
  assert.match(recusa.ver('nuvem.erro'), /SUPABASE_ANON_KEY/);
});

test('nuvem: lê mais de mil linhas e traz a conversa de quem não veio nesta busca', async () => {
  const muitas = Array.from({ length: 2300 }, (_, i) => ({ nome: `Loja ${i}`, cidade: 'Porto Imaginário', id: `linha-${i + 1}` }));
  Object.assign(muitas[2250], { nome: 'Cerâmica Barroluz', status: 'proposta' });
  const crm = comNuvem(nuvemFalsa(muitas));
  await crm.fazer('sincronizar()');
  const [ceramica] = crm.daEmpresa('Cerâmica Barroluz');
  assert.deepEqual([ceramica.status, ceramica.antes], ['proposta', true]);
  assert.equal(crm.ver('EMPRESAS.length'), LOJAS.length + 1, 'quem está em Novo e não veio na busca não enche a tela');
});

test('nuvem: a chave nova vai só no apikey, e a antiga vai também no Authorization', async () => {
  for (const [chave, tem] of [['sb_publishable_chave_de_mentira', false], ['eyJ-chave-antiga-de-mentira', true]]) {
    const crm = comNuvem(nuvemFalsa([]), { chave });
    await crm.fazer('sincronizar()');
    assert.equal(crm.pedidos[0].cabecalhos.apikey, chave);
    assert.equal('Authorization' in crm.pedidos[0].cabecalhos, tem);
  }
});

test('nuvem desligada: nenhum pedido sai do computador', async () => {
  const crm = abrir({ leads: LOJAS });
  crm.fazer("mover('1', 'ganhou')");
  await crm.fazer('sincronizar()');
  await crm.passar(600000);
  assert.deepEqual(crm.pedidos, []);
});
