// O que o CRM troca com o Supabase: dois computadores não apagam um ao outro, e o que falhou não aparece como salvo.
// Uso, na raiz do projeto: node --test tests/crm.test.js tests/nuvem.test.js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { abrir, comNuvem, copia, loja, navegador, nuvemFalsa, sorteio, ESTADO_141, LOJAS } = require('./crm_de_mentira.js');

const [PADARIA, OFICINA, LIVRARIA] = LOJAS;
const textos = linha => linha.notes.map(n => n.text);
const gravacoes = crm => crm.pedidos.filter(p => p.metodo === 'PATCH');
const situacao = crm => crm.ver('situacaoDaNuvem().texto');
async function computadores(falsa, n = 2, mais = {}) { // n navegadores já sincronizados com a mesma nuvem
  const todos = Array.from({ length: n }, () => comNuvem(falsa, mais));
  for (const crm of todos) await crm.fazer('sincronizar()');
  return todos;
}

/* ---------- Ler e gravar ---------- */
test('liga cada linha à empresa certa, traz a etapa de lá e grava só o que mudou', async () => {
  const falsa = nuvemFalsa([LIVRARIA, { ...PADARIA, status: 'respondeu', notes: [{ t: 5, text: 'de outro computador' }] }]), [crm] = await computadores(falsa, 1);
  assert.deepEqual([crm.r(1).status, crm.notas(1), crm.r(3).status], ['respondeu', ['de outro computador'], 'novo']);
  assert.equal(gravacoes(crm).length, 0, 'só ler não grava nada');
  crm.fazer("mover('3', 'agendado'); guardarPasso('3', '2026-12-28', 'Reunião', '')");
  await crm.passar(1500);
  assert.deepEqual([falsa.da('Livraria Papeluna').status, falsa.da('Livraria Papeluna').proximo_passo_em, falsa.da('Padaria Trigalume').status], ['agendado', '2026-12-28T00:00:00+00:00', 'respondeu']);
  assert.deepEqual([gravacoes(crm).length, situacao(crm)], [1, 'Salvo na nuvem']);
  await crm.passar(61000);
  await crm.fazer('sincronizar()'); // lê de volta o que gravou: mesma coisa, com as chaves em outra ordem
  assert.deepEqual([crm.r(3).proximo_passo_em, crm.r(3).subir, gravacoes(crm).length], ['2026-12-28', undefined, 1]);
  crm.fazer("mover('3', 'novo')");
  await crm.passar(1500);
  assert.equal(falsa.da('Livraria Papeluna').proximo_passo_em, null);
});

test('lê mais de mil linhas e traz a conversa de quem não veio nesta busca', async () => {
  const muitas = Array.from({ length: 2300 }, (_, i) => ({ nome: `Loja ${i}`, cidade: 'Porto Imaginário' }));
  Object.assign(muitas[2250], { nome: 'Cerâmica Barroluz', status: 'proposta', nicho_cliente: 'Cerâmica' });
  const [crm] = await computadores(nuvemFalsa(muitas), 1), [ceramica] = crm.daEmpresa('Cerâmica Barroluz');
  assert.deepEqual([ceramica.status, ceramica.antes], ['proposta', true]);
  assert.equal(crm.ver("EMPRESAS.find(l => l.nome === 'Cerâmica Barroluz').nicho_cliente"), 'Cerâmica', 'entra com a ficha inteira');
  assert.equal(crm.ver('EMPRESAS.length'), LOJAS.length + 1, 'quem está em Novo e não veio na busca não enche a tela');
});

test('a chave nova vai só no apikey, e a antiga vai também no Authorization', async () => {
  for (const [chave, tem] of [['sb_publishable_chave_de_mentira', false], ['eyJ-chave-antiga-de-mentira', true]]) {
    const [crm] = await computadores(nuvemFalsa(), 1, { chave });
    assert.deepEqual([crm.pedidos[0].cabecalhos.apikey, 'Authorization' in crm.pedidos[0].cabecalhos], [chave, tem]);
  }
});

test('nuvem desligada: nenhum pedido sai do computador', async () => {
  for (const mais of [{}, { nuvem: () => ({}), agencia: '' }, { nuvem: () => ({}), url: 'cole aqui' }, { nuvem: () => ({}), chave: 'curta' }, { nuvem: () => ({}), demonstracao: true }]) {
    const crm = abrir({ leads: LOJAS, ...mais });
    crm.fazer("mover('1', 'ganhou')");
    assert.equal(await crm.fazer('sincronizar(true)'), false);
    await crm.passar(600000);
    assert.deepEqual(crm.pedidos, []);
  }
});

/* ---------- Dois computadores ---------- */
test('notas dos dois lados se somam, e o que foi desfeito não volta', async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, notes: [{ t: 5, text: 'de lá' }] }]), [crm] = await computadores(falsa, 1);
  falsa.gravar(falsa.linhas[0], { notes: [{ t: 9, text: 'de lá, depois' }, ...falsa.linhas[0].notes] });
  crm.nota(1, 'daqui');
  await crm.passar(1500);
  assert.deepEqual(textos(falsa.linhas[0]), ['daqui', 'de lá, depois', 'de lá']);
  crm.desfazer();
  await crm.passar(1500);
  assert.deepEqual([textos(falsa.linhas[0]), crm.notas(1)], [['de lá, depois', 'de lá'], ['de lá, depois', 'de lá']]);
});

test('duas gravações no mesmo instante: as duas notas ficam', async () => {
  const falsa = nuvemFalsa([PADARIA]), [a, b] = await computadores(falsa);
  a.nota(1, 'da A'); b.nota(1, 'da B');
  let uma = true;
  falsa.antes = async p => { if (p.metodo === 'PATCH' && uma) { uma = false; await b.passar(1500); } }; // a B grava entre a leitura e a gravação da A
  await a.passar(1500);
  assert.deepEqual([textos(falsa.linhas[0]).sort(), a.notas(1).sort(), situacao(a)], [['da A', 'da B'], ['da A', 'da B'], 'Salvo na nuvem']);
  assert.equal(gravacoes(a).length, 2, 'a primeira não valeu, porque a linha tinha mudado');
});

test('anotar num computador desatualizado não devolve a etapa para trás', async () => {
  const falsa = nuvemFalsa([PADARIA]), [velho, novo] = await computadores(falsa);
  novo.fazer("mover('1', 'ganhou')");
  await novo.passar(1500);
  assert.equal(velho.r(1).status, 'novo');
  velho.nota(1, 'liguei agora');
  await velho.passar(1500);
  assert.deepEqual([falsa.linhas[0].status, textos(falsa.linhas[0]), velho.r(1).status], ['ganhou', ['liguei agora'], 'ganhou']);
});

const marcados = (falsa, ...crms) => [...crms.map(crm => crm.r(1)), falsa.linhas[0]].map(r => [r.status, r.activity.filter(a => a.type === 'conflito').map(a => a.outra.status)]);
test('os dois mudaram a etapa: fica a mais avançada, com qualquer relógio e em qualquer ordem, e a pessoa confere', async () => {
  for (const horas of [-48, 0, 48]) for (const primeiro of [0, 1]) {
    const falsa = nuvemFalsa([PADARIA]), um = comNuvem(falsa), outro = comNuvem(falsa, { agora: new Date(Date.parse('2026-12-23T10:00:00') + horas * 36e5).toISOString() }), caso = `relógio ${horas} h, primeiro ${primeiro}`;
    for (const crm of [um, outro]) await crm.fazer('sincronizar()');
    um.fazer("mover('1', 'ganhou')");
    outro.fazer("mover('1', 'proposta'); guardarPasso('1', somar(hoje(), 1), 'Cobrar resposta', '')");
    for (const crm of primeiro ? [outro, um] : [um, outro]) await crm.passar(1500);
    for (const crm of [um, outro]) await crm.fazer('sincronizar(true)');
    assert.deepEqual(marcados(falsa, um, outro), Array(3).fill(['ganhou', ['proposta']]), caso);
    assert.deepEqual([um, outro].map(crm => crm.r(1).proximo_passo_em), ['', ''], `${caso}: venda feita não volta para a fila de ligações`);
    assert.deepEqual(um.r(1).activity, outro.r(1).activity, `${caso}: o histórico guarda as duas, igual nos dois`);
    assert.deepEqual([um, outro].map(crm => crm.ver('emDuvida().length')), [1, 1]);
    outro.fazer(`conferirEtapa('1', ${!!primeiro}, duvidaDe('1'))`); // uma vez confirma, na outra fica com a que não valeu
    await outro.passar(1500);
    await um.fazer('sincronizar(true)');
    assert.deepEqual(marcados(falsa, um, outro), Array(3).fill([primeiro ? 'proposta' : 'ganhou', []]), `${caso}: conferido num, conferido nos dois`);
    assert.equal(um.r(1).proximo_passo_tipo, primeiro ? 'Cobrar resposta' : '');
  }
});

test('um computador vendeu, voltou atrás e vendeu de novo enquanto o outro mudava: a venda não some calada', async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, status: 'ganhou' }]), [um, outro] = await computadores(falsa);
  um.fazer("mover('1', 'proposta')");
  outro.fazer("mover('1', 'respondeu')");
  um.fazer("mover('1', 'ganhou')");
  await outro.passar(1500);
  await um.passar(1500);
  await outro.fazer('sincronizar(true)');
  assert.deepEqual(marcados(falsa, um, outro), Array(3).fill(['ganhou', ['respondeu']]));
});

test('aba atropelada junta o que é dela e envia de primeira, com a versão mais nova da nuvem', async () => {
  const falsa = nuvemFalsa([PADARIA]), nav = navegador({ leads: LOJAS, nuvem: p => falsa.responder(p) }), uma = nav.aba(), outra = nav.aba();
  for (const { crm } of nav.abas) { await crm.fazer('sincronizar()'); nav.assentar(); }
  outra.crm.fazer("mover('1', 'respondeu')");
  await outra.crm.passar(1500); // já está na nuvem, e o recado ainda não chegou à outra aba
  uma.crm.nota(1, 'da primeira aba');
  nav.sair(uma);
  nav.assentar();
  await uma.crm.passar(1500);
  assert.deepEqual([textos(falsa.linhas[0]), falsa.linhas[0].status, gravacoes(uma.crm).length, situacao(uma.crm)], [['da primeira aba'], 'respondeu', 1, 'Salvo na nuvem']);
});

test('aba atropelada não esquece o que já tinha lido da nuvem, nem envia de novo', async () => {
  const falsa = nuvemFalsa([PADARIA]), nav = navegador({ leads: LOJAS, nuvem: p => falsa.responder(p) }), uma = nav.aba(), outra = nav.aba();
  for (const { crm } of nav.abas) { await crm.fazer('sincronizar()'); nav.assentar(); }
  falsa.gravar(falsa.linhas[0], { status: 'respondeu' });
  await uma.crm.fazer('sincronizar(true)');
  outra.crm.fazer("rascunhar('1', 'nota-nova', 'texto começado'); guardarRascunho()"); // sem saber da etapa nova
  while (nav.sair(uma));
  nav.assentar(); // a segunda gravou por último, e o que a primeira tinha lido saiu do navegador
  await uma.crm.passar(1500); // a primeira percebe e lê de novo
  nav.assentar();
  for (const { crm } of nav.abas) {
    await crm.passar(1500);
    assert.deepEqual([crm.r(1).status, crm.r(1).rascunho, crm.r(1).versao, situacao(crm), gravacoes(crm).length], ['respondeu', { 'nota-nova': 'texto começado' }, falsa.linhas[0].updated_at, 'Salvo na nuvem', 0]);
  }
});

test('duas abas e outro computador mexendo ao mesmo tempo: toda nota chega à nuvem e aos três', async () => {
  for (let semente = 1; semente <= 30; semente++) {
    const falsa = nuvemFalsa(LOJAS), nav = navegador({ leads: LOJAS, nuvem: p => falsa.responder(p) }), sorte = sorteio(semente), notas = new Set();
    nav.aba(); nav.aba();
    const todos = [...nav.abas.map(a => a.crm), comNuvem(falsa)];
    for (const crm of todos) await crm.fazer('sincronizar()');
    const mexe = () => {
      const crm = todos[sorte(3)], id = 1 + sorte(3), texto = `nota ${notas.size + 1}`;
      if (sorte(3)) { crm.nota(id, texto); notas.add(texto); } else crm.fazer(`mover('${id}', '${['abordado', 'respondeu', 'ganhou'][sorte(3)]}')`);
    };
    falsa.antes = () => { if (!sorte(5)) mexe(); const a = nav.abas[sorte(2)]; nav[sorte(2) ? 'chegar' : 'sair'](a); }; // no meio do pedido também
    for (let i = 0; i < 25; i++) {
      for (const crm of todos) await crm.passar(400);
      if (sorte(2)) mexe();
      const a = nav.abas[sorte(2)];
      nav[sorte(2) ? 'chegar' : 'sair'](a);
    }
    falsa.antes = null;
    for (let volta = 0; volta < 3; volta++) { nav.assentar(); for (const crm of todos) { await crm.passar(1500); await crm.fazer('sincronizar(true)'); } }
    nav.assentar();
    const quais = notas => notas.flat().sort(), todas = [...notas].sort();
    assert.deepEqual(quais(falsa.linhas.map(textos)), todas, `semente ${semente}: faltou ou sobrou nota na nuvem`);
    for (const crm of todos) assert.deepEqual([quais([1, 2, 3].map(crm.notas)), situacao(crm), [1, 2, 3].map(id => crm.r(id).status)], [todas, 'Salvo na nuvem', LOJAS.map(l => falsa.da(l.nome).status)], `semente ${semente}`);
  }
});

test('o que mudou enquanto a gravação ia também sobe', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1);
  crm.fazer("mover('1', 'abordado')");
  falsa.antes = p => { if (p.metodo === 'PATCH') { falsa.antes = null; crm.nota(1, 'escrita no meio'); } };
  await crm.passar(3000);
  assert.deepEqual([crm.notas(1), textos(falsa.linhas[0]), falsa.linhas[0].status, situacao(crm)], [['escrita no meio'], ['escrita no meio'], 'abordado', 'Salvo na nuvem']);
});

test('gravação que aparece na nuvem com alguns segundos de atraso não passa despercebida', async () => {
  const falsa = nuvemFalsa([PADARIA, OFICINA]), [uma, outra] = falsa.linhas, ha = s => new Date(Date.parse(outra.updated_at) - s * 1000).toISOString();
  uma.updated_at = ha(20);
  const [crm] = await computadores(falsa, 1);
  Object.assign(uma, { status: 'ganhou', updated_at: ha(4) }); // começou antes da outra e terminou depois
  await crm.passar(61000);
  await crm.fazer('sincronizar()');
  assert.equal(crm.r(1).status, 'ganhou');
});

test('duas linhas da mesma empresa na nuvem: cada conversa continua na sua', async () => {
  const cera = notes => ({ nome: 'Cerâmica Barroluz', cidade: 'Vila Inventada', status: 'respondeu', notes }), falsa = nuvemFalsa([cera([{ t: 5, text: 'uma' }]), cera([{ t: 6, text: 'outra' }])]), [crm] = await computadores(falsa, 1);
  assert.deepEqual(crm.daEmpresa('Cerâmica Barroluz').map(r => r.notes[0].text), ['uma', 'outra']);
  const reaberto = comNuvem(falsa, { guarda: crm.guarda });
  await reaberto.fazer('sincronizar()');
  for (const r of reaberto.daEmpresa('Cerâmica Barroluz')) reaberto.nota(r.id, `junto de ${r.notes[0].text}`);
  await reaberto.passar(1500);
  assert.deepEqual(falsa.linhas.map(textos), [['junto de uma', 'uma'], ['junto de outra', 'outra']]);
});

test('resposta atrasada não desfaz o que mudou enquanto ela vinha', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1);
  await crm.passar(61000);
  let solta;
  falsa.depois = p => p.metodo === 'GET' && !solta ? new Promise(ok => { solta = ok; }) : undefined; // a leitura sai com a etapa antiga e demora
  const lendo = crm.fazer('sincronizar()');
  await new Promise(setImmediate);
  crm.fazer("mover('1', 'ganhou')");
  solta();
  await lendo;
  await crm.passar(1500);
  assert.deepEqual([crm.r(1).status, falsa.linhas[0].status], ['ganhou', 'ganhou']);
  crm.fazer(`receber(EMPRESAS[0], ${JSON.stringify({ ...falsa.linhas[0], status: 'novo', updated_at: '2026-12-22T12:00:00.000001+00:00' })})`);
  assert.equal(crm.r(1).status, 'ganhou', 'versão mais velha que a já lida não vale');
});

test('a mesma página ora com nuvem, ora sem: nada volta para trás', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm, outro] = await computadores(falsa);
  const local = abrir({ leads: LOJAS, guarda: crm.guarda });
  local.nota(1, 'anotada sem nuvem');
  outro.fazer("mover('1', 'ganhou')");
  await outro.passar(1500);
  const deVolta = comNuvem(falsa, { guarda: crm.guarda });
  await deVolta.fazer('sincronizar()');
  assert.deepEqual([deVolta.r(1).status, falsa.linhas[0].status, textos(falsa.linhas[0])], ['ganhou', 'ganhou', ['anotada sem nuvem']]);
});

test('trocar de projeto na nuvem leva o andamento daqui, sem confundir as linhas', async () => {
  const uma = nuvemFalsa([PADARIA, OFICINA]), [crm] = await computadores(uma, 1);
  crm.fazer("mover('1', 'proposta')");
  await crm.passar(1500);
  const outra = nuvemFalsa([{ ...OFICINA, linha: 'la-1' }, { ...PADARIA, linha: 'la-2', notes: [{ t: 7, text: 'do outro projeto' }] }]), la = comNuvem(outra, { guarda: crm.guarda, url: 'https://outra.example' });
  await la.fazer('sincronizar()');
  assert.deepEqual([outra.da('Padaria Trigalume').status, textos(outra.da('Padaria Trigalume')), outra.da('Oficina Brumazul').status], ['proposta', ['do outro projeto'], 'novo']);
});

/* ---------- Quando algo falha ---------- */
test('sem conexão guarda aqui, avisa quantas faltam e envia quando volta', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1);
  falsa.fora = true;
  crm.fazer("mover('1', 'ganhou')");
  await crm.passar(1500);
  assert.deepEqual([crm.ver('situacaoDaNuvem()'), crm.salvo().leads[1].status, falsa.linhas[0].status], [{ classe: 'falha', texto: '1 mudança por enviar', curto: '1 por enviar' }, 'ganhou', 'novo']);
  const reaberto = comNuvem(falsa, { guarda: crm.guarda }); // fechou a página antes de a conexão voltar
  falsa.fora = false;
  await reaberto.fazer('sincronizar()');
  assert.deepEqual([falsa.linhas[0].status, situacao(reaberto)], ['ganhou', 'Salvo na nuvem']);
  await crm.passar(6000); // e a página que ficou aberta tenta de novo sozinha
  assert.equal(situacao(crm), 'Salvo na nuvem');
});

test('se ela deixa ler e não deixa gravar, diz isso em vez de fingir que salvou', async () => {
  const falsa = nuvemFalsa([PADARIA], { gravaNada: true }), [crm] = await computadores(falsa, 1);
  crm.fazer("mover('1', 'ganhou')");
  await crm.passar(1500);
  assert.match(crm.ver('nuvem.erro'), /não deixou gravar/);
  assert.deepEqual([crm.r(1).subir, situacao(crm)], [true, '1 mudança por enviar']);
  for (const [status, texto] of [[401, /SUPABASE_ANON_KEY/], [404, /setup_supabase/], [400, /setup_supabase/], [500, /erro 500/]]) {
    const [recusa] = await computadores(nuvemFalsa([], { status }), 1);
    assert.match(recusa.ver('nuvem.erro'), texto);
  }
});

test('valor fora do formato na nuvem não muda nada aqui, e o CRM diz qual linha corrigir', async () => {
  for (const torto of [{ status: 'Vendido' }, { notes: 'ligar amanhã' }, { activity: null }, { outreach_state: [] }, { outreach_state: { direta: 'aprovado' } },
    { notes: [{ t: 5 }] }, { notes: [{ t: 5, text: ' ' }] }, { notes: [{ text: 'minha nota' }] }, { notes: [null] }, { activity: [{ t: 5, type: 'wa' }] },
    { notes: [{ t: 5, text: '', msg: 'minha nota' }] }, { notes: [{ t: 5, text: 55, msg: 'minha nota' }] }, { updated_at: 'infinity' }]) { // a cópia do texto que está em msg não vale: quem lê a nota olha primeiro o text
    const falsa = nuvemFalsa([{ ...PADARIA, status: 'respondeu', notes: [{ t: 5, text: 'minha nota' }] }]), [crm] = await computadores(falsa, 1), caso = JSON.stringify(torto);
    falsa.gravar(falsa.linhas[0], { status: 'proposta' });
    Object.assign(falsa.linhas[0], torto);
    await crm.fazer('sincronizar(true)');
    assert.deepEqual([crm.r(1).status, crm.notas(1)], ['respondeu', ['minha nota']], caso);
    assert.match(crm.ver('nuvem.erro'), /Corrija a linha linha-1 da tabela leads/, caso);
    crm.nota(1, 'outra');
    await crm.passar(1500);
    assert.deepEqual([gravacoes(crm).length, crm.notas(1)], [0, ['outra', 'minha nota']], caso);
  }
});

test('confirmação que não diz a linha certa não vale como salva', async () => {
  for (const corpo of [[{}], [null], [{ id: 'linha-2', updated_at: '2026-12-23T12:00:01+00:00' }], [{ id: 'linha-1', updated_at: 'agora há pouco' }]]) {
    let torta = true;
    const falsa = nuvemFalsa([PADARIA, OFICINA]), crm = comNuvem(falsa, { nuvem: async p => { const certa = await falsa.responder(p); return torta && p.metodo === 'PATCH' ? { corpo } : certa; } });
    await crm.fazer('sincronizar()');
    crm.nota(1, 'combinado');
    await crm.passar(1500);
    assert.equal(situacao(crm), '1 mudança por enviar', JSON.stringify(corpo));
    torta = false;
    await crm.passar(6000);
    assert.deepEqual([textos(falsa.linhas[0]), crm.notas(1), situacao(crm)], [['combinado'], ['combinado'], 'Salvo na nuvem']);
  }
});

test('mudança feita no mesmo milésimo de segundo da que já veio também chega', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1), [linha] = falsa.linhas;
  Object.assign(linha, { status: 'respondeu', updated_at: linha.updated_at.replace('001+', '002+') });
  await crm.fazer('sincronizar(true)');
  assert.equal(crm.r(1).status, 'respondeu');
});

test('resposta sem uma das colunas não apaga a nota daqui', async () => {
  for (const coluna of ['notes', 'status', 'outreach_state', 'updated_at']) {
    const falsa = nuvemFalsa([{ ...PADARIA, status: 'respondeu', notes: [{ t: 5, text: 'minha nota' }] }]), [crm] = await computadores(falsa, 1);
    await crm.passar(61000);
    falsa.esconde = coluna;
    falsa.gravar(falsa.linhas[0], { status: 'proposta' });
    await crm.fazer('sincronizar()');
    assert.deepEqual([crm.r(1).status, crm.notas(1)], ['respondeu', ['minha nota']], coluna);
    assert.match(crm.ver('nuvem.erro'), /pela metade/);
    crm.nota(1, 'outra');
    await crm.passar(1500);
    assert.deepEqual([crm.notas(1), textos(falsa.linhas[0])], [['outra', 'minha nota'], ['minha nota']]);
  }
});

for (const volta of ['linha-nova', 'a mesma']) test(`linha apagada na nuvem: a conversa fica aqui, o topo avisa, e ela sobe se a linha voltar vazia (${volta})`, async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, status: 'respondeu', notes: [{ t: 5, text: 'minha nota' }] }, OFICINA]), [crm] = await computadores(falsa, 1);
  const [era] = falsa.linhas.splice(0, 1);
  crm.nota(1, 'nota nova');
  await crm.passar(1500);
  assert.deepEqual([crm.notas(1), crm.ver('situacaoDaNuvem()')], [['nota nova', 'minha nota'], { classe: 'falha', texto: '1 fora da nuvem', curto: '1 fora' }]);
  falsa.linhas.push({ ...copia(era), ...(volta !== 'a mesma' && { id: volta }), status: 'novo', notes: [] }); // a busca seguinte recriou a linha
  await crm.fazer('sincronizar(true)');
  assert.deepEqual([falsa.da('Padaria Trigalume').status, textos(falsa.da('Padaria Trigalume')), crm.notas(1), situacao(crm)], ['respondeu', ['nota nova', 'minha nota'], ['nota nova', 'minha nota'], 'Salvo na nuvem']);
});

test('sincronizar na mão lê a nuvem na hora, mesmo que ela tenha acabado de ser lida', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm, outro] = await computadores(falsa);
  outro.fazer("mover('1', 'ganhou')");
  await outro.passar(1500);
  await crm.fazer('sincronizar()');
  assert.equal(crm.r(1).status, 'novo', 'sozinha, ela lê de novo só depois de um minuto');
  await crm.fazer('sincronizar(true)');
  assert.equal(crm.r(1).status, 'ganhou');
});

test('a gravação chegou e a resposta se perdeu: desfazer depois disso funciona', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1);
  falsa.depois = p => { if (p.metodo === 'PATCH') { falsa.depois = null; throw new TypeError('Failed to fetch'); } };
  crm.nota(1, 'gravada sem resposta');
  crm.fazer("mover('1', 'abordado')");
  await crm.passar(1500);
  assert.deepEqual([falsa.linhas[0].status, situacao(crm)], ['abordado', '1 mudança por enviar']);
  crm.desfazer();
  await crm.passar(6000);
  assert.deepEqual([falsa.linhas[0].status, crm.r(1).status, textos(falsa.linhas[0]), situacao(crm)], ['novo', 'novo', ['gravada sem resposta'], 'Salvo na nuvem']);
});

test('a resposta se perdeu, a pessoa desfez e outra mexeu na linha: a nota desfeita não reaparece', async () => {
  for (const conhecia of [true, false]) { // na segunda vez, a nota é de antes de este computador ler a nuvem
    const falsa = nuvemFalsa([PADARIA]), crm = comNuvem(falsa), [outro] = await computadores(falsa, 1);
    if (conhecia) await crm.fazer('sincronizar()');
    falsa.depois = p => { if (p.metodo === 'PATCH') { falsa.depois = null; throw new TypeError('Failed to fetch'); } };
    crm.nota(1, 'engano');
    await crm.passar(1500);
    crm.desfazer();
    await outro.fazer('sincronizar(true)');
    outro.nota(1, 'do outro computador');
    await outro.passar(1500);
    assert.deepEqual(textos(falsa.linhas[0]).sort(), ['do outro computador', 'engano']);
    await crm.passar(6000);
    await outro.fazer('sincronizar(true)');
    assert.deepEqual([textos(falsa.linhas[0]), crm.notas(1), outro.notas(1), situacao(crm)], [...Array(3).fill(['do outro computador']), 'Salvo na nuvem'], `conhecia a nuvem: ${conhecia}`);
  }
});

test('desfez sem conexão e fechou a página: a nuvem também volta atrás quando a conexão volta', async () => {
  const falsa = nuvemFalsa([PADARIA]), [crm] = await computadores(falsa, 1);
  crm.nota(1, 'engano');
  await crm.passar(1500);
  assert.deepEqual(textos(falsa.linhas[0]), ['engano']);
  falsa.fora = true;
  crm.desfazer();
  await crm.passar(1500);
  assert.equal(crm.ver('temAndamento(reg(1))'), false);
  falsa.fora = false;
  const reaberto = comNuvem(falsa, { guarda: crm.guarda });
  await reaberto.fazer('sincronizar()');
  assert.deepEqual([textos(falsa.linhas[0]), reaberto.notas(1)], [[], []]);
});

test('outra aba grava por cima enquanto a resposta não chega: a nota que só estava na nuvem não é apagada de lá', async () => {
  const falsa = nuvemFalsa([PADARIA]), nav = navegador({ leads: LOJAS, nuvem: p => falsa.responder(p) }), uma = nav.aba(), outra = nav.aba();
  for (const { crm } of nav.abas) { await crm.fazer('sincronizar()'); nav.assentar(); }
  falsa.gravar(falsa.linhas[0], { notes: [{ t: 5, text: 'de outro computador' }] });
  falsa.depois = p => {
    if (p.metodo !== 'PATCH') return;
    falsa.depois = null;
    outra.crm.fazer("rascunhar('2', 'nota-nova', 'texto começado'); guardarRascunho()"); // ainda sem saber de nada
    while (nav.sair(uma));
    nav.assentar();
  };
  uma.crm.nota(1, 'desta aba');
  await uma.crm.passar(1500);
  for (let vez = 0; vez < 3; vez++) for (const { crm } of nav.abas) { nav.assentar(); await crm.passar(1500); }
  assert.deepEqual([textos(falsa.linhas[0]).sort(), ...nav.abas.map(({ crm }) => crm.notas(1).sort())], Array(3).fill(['de outro computador', 'desta aba']));
  assert.equal(situacao(uma.crm), 'Salvo na nuvem');
});

test('outra aba grava por cima no meio de uma leitura parcial: a leitura recomeça, inteira', async () => {
  const falsa = nuvemFalsa([PADARIA, OFICINA]), nav = navegador({ leads: LOJAS, nuvem: p => falsa.responder(p) }), uma = nav.aba(), outra = nav.aba();
  for (const { crm } of nav.abas) { await crm.fazer('sincronizar()'); nav.assentar(); }
  falsa.gravar(falsa.linhas[0], { status: 'respondeu' });
  for (let n = 0; n < 20; n++) falsa.gravar(falsa.linhas[1], { status: 'abordado' }); // a Oficina mudou depois, e a leitura parcial começa por ela
  await uma.crm.fazer('sincronizar(true)');
  await uma.crm.passar(61000);
  falsa.depois = () => {
    falsa.depois = null;
    outra.crm.fazer("rascunhar('3', 'nota-nova', 'texto começado'); guardarRascunho()"); // sem saber que a Padaria respondeu
    while (nav.sair(uma));
    nav.assentar();
  };
  await uma.crm.fazer('sincronizar()');
  assert.deepEqual([uma.crm.r(1).status, uma.crm.r(2).status], ['respondeu', 'abordado']);
});

/* ---------- Versão 1 e nuvem ---------- */
test('conversa da versão 1 que já está na nuvem não pergunta de novo', async () => {
  const { leads, invictus_crm: v1 } = ESTADO_141, falsa = nuvemFalsa(leads.map(l => ({ ...l, ...v1.leads[l.id] }))), crm = comNuvem(falsa, { leads, v1 });
  assert.equal(crm.ver('v1PorConferir()'), false, 'espera a nuvem responder');
  await crm.fazer('sincronizar()');
  assert.deepEqual([crm.ver('v1PorConferir()'), crm.emAndamento().length], [false, 8]);
  const semRede = comNuvem(nuvemFalsa([], { fora: true }), { leads, v1 });
  await semRede.fazer('sincronizar()');
  assert.equal(semRede.ver('v1PorConferir()'), true, 'sem resposta da nuvem, pergunta');
});

/* ---------- Zerar ---------- */
test('zerar espera a nuvem, e a cópia leva o que só estava lá', async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, status: 'ganhou', notes: [{ t: 5, text: 'vendida em outro computador' }] }, OFICINA]), crm = comNuvem(falsa);
  await crm.fazer('abrirZerar()'); // antes da primeira leitura
  assert.deepEqual(crm.janelas.at(-1), ['zerar', false]);
  assert.equal(crm.emAndamento().length, 1);
  await crm.fazer('zerarMesmo(1)');
  await crm.passar(1500);
  assert.equal(crm.copias[0].leads[1].notes[0].text, 'vendida em outro computador');
  assert.deepEqual([falsa.linhas[0].status, falsa.linhas[0].notes, crm.emAndamento(), crm.aviso()], ['novo', [], [], 'Andamento zerado.']);
  crm.desfazer();
  await crm.passar(1500);
  assert.deepEqual([falsa.linhas[0].status, textos(falsa.linhas[0]), situacao(crm)], ['ganhou', ['vendida em outro computador'], 'Salvo na nuvem']);
});

test('zerar sem conferir a nuvem não acontece, e a pessoa pode desistir no meio', async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, status: 'ganhou' }]), [crm] = await computadores(falsa, 1);
  falsa.fora = true;
  await crm.fazer('abrirZerar()');
  assert.match(crm.janelas.at(-1)[1], /Não deu para conferir a nuvem agora. Nada mudou/);
  await crm.fazer('zerarMesmo(1)');
  assert.deepEqual([crm.copias.length, crm.r(1).status], [0, 'ganhou']);
  falsa.fora = false;
  crm.fecharJanela();
  await crm.fazer('zerarMesmo(1)');
  assert.deepEqual([crm.copias.length, crm.r(1).status, falsa.linhas[0].status], [0, 'ganhou', 'ganhou']);
});

test('zerar não apaga a venda que outro computador fez no mesmo segundo, e o que ficou por enviar sobe depois', async () => {
  const falsa = nuvemFalsa([{ ...PADARIA, status: 'ganhou' }, { ...OFICINA, status: 'proposta' }]), [crm] = await computadores(falsa, 1);
  await crm.fazer('zerarMesmo(2)');
  falsa.gravar(falsa.linhas[1], { status: 'ganhou', notes: [{ t: 9, text: 'fechou agora' }] });
  await crm.passar(1500);
  assert.deepEqual([falsa.linhas.map(l => l.status), crm.r(1).status, crm.r(2).status, crm.notas(2), situacao(crm)], [['novo', 'ganhou'], 'novo', 'ganhou', ['fechou agora'], 'Salvo na nuvem']);
  assert.equal(crm.ver('emDuvida().length'), 1, 'e a pessoa confere');
  falsa.antes = p => { if (p.metodo === 'PATCH') throw new TypeError('Failed to fetch'); }; // a conexão caiu no meio
  await crm.fazer('zerarMesmo(1)');
  await crm.passar(1500);
  assert.deepEqual([crm.r(2).status, falsa.linhas[1].status, situacao(crm)], ['novo', 'ganhou', '1 mudança por enviar']);
  falsa.antes = null;
  const reaberto = comNuvem(falsa, { guarda: crm.guarda });
  await reaberto.fazer('sincronizar()');
  assert.deepEqual([reaberto.r(2).status, falsa.linhas[1].status, textos(falsa.linhas[1]), situacao(reaberto)], ['novo', 'novo', [], 'Salvo na nuvem']);
});

test('empresa de busca anterior que foi zerada sai da lista, e volta com o Desfazer', async () => {
  const falsa = nuvemFalsa([{ ...loja(9, 'Cerâmica Barroluz'), status: 'proposta' }]), [crm] = await computadores(falsa, 1);
  assert.equal(crm.daEmpresa('Cerâmica Barroluz').length, 1);
  await crm.fazer('zerarMesmo(1)');
  await crm.passar(1500);
  assert.deepEqual([crm.daEmpresa('Cerâmica Barroluz').length, falsa.linhas[0].status], [0, 'novo']);
  crm.desfazer();
  await crm.passar(1500);
  assert.deepEqual([crm.daEmpresa('Cerâmica Barroluz').map(r => r.status), falsa.linhas[0].status], [['proposta'], 'proposta']);
});
