const LIMITE = 10;
const $ = (id) => document.getElementById(id);

let pagina = 1;
let tagAtiva = '';
let emEdicao = null; // tarefa aberta no formulário, ou null ao criar
let ultimaBusca = 0;

async function api(caminho, opcoes = {}) {
  let resposta;
  try {
    resposta = await fetch(`/tarefas${caminho}`, {
      headers: { 'Content-Type': 'application/json' },
      ...opcoes,
    });
  } catch {
    throw new Error('Sem conexão com o servidor. Confira se ele está rodando.');
  }
  if (resposta.status === 404) {
    throw new Error('Essa tarefa não existe mais. A lista foi atualizada.');
  }
  if (!resposta.ok) {
    throw new Error(`O servidor recusou o pedido (erro ${resposta.status}).`);
  }
  return resposta.status === 204 ? null : resposta.json();
}

function avisar(mensagem = '') {
  $('aviso').textContent = mensagem;
  $('aviso').hidden = !mensagem;
}

// cria um elemento; o texto entra por textContent, nunca como HTML
function criar(nome, classe = '', texto = '') {
  const elemento = document.createElement(nome);
  elemento.className = classe;
  elemento.textContent = texto;
  return elemento;
}

function botao(texto, classe, aoClicar) {
  const elemento = criar('button', classe, texto);
  elemento.type = 'button';
  elemento.addEventListener('click', aoClicar);
  return elemento;
}

function formatarData(texto) {
  return new Date(texto).toLocaleString('pt-BR', {
    dateStyle: 'short',
    timeStyle: 'short',
  });
}

function desenharTarefa(tarefa) {
  const item = criar('li', `tarefa${tarefa.concluida ? ' concluida' : ''}`);

  const marcar = criar('label', 'marcar');
  const caixa = criar('input');
  caixa.type = 'checkbox';
  caixa.checked = tarefa.concluida;
  caixa.setAttribute('aria-label', `Concluir ${tarefa.titulo}`);
  caixa.addEventListener('change', () => concluir(tarefa, caixa, item));
  marcar.append(caixa);

  const conteudo = criar('div', 'conteudo');
  const titulo = criar('p', 'titulo');
  titulo.append(criar('span', '', tarefa.titulo));
  conteudo.append(titulo);
  if (tarefa.descricao) {
    conteudo.append(criar('p', 'descricao', tarefa.descricao));
  }
  const tags = criar('div', 'tags');
  for (const tag of tarefa.tags) {
    const etiqueta = botao(tag, '', () => filtrarPorTag(tag));
    etiqueta.setAttribute('aria-label', `Ver só a tag ${tag}`);
    tags.append(etiqueta);
  }
  const alterada = tarefa.data_atualizacao !== tarefa.data_criacao;
  const data = alterada
    ? `Alterada em ${formatarData(tarefa.data_atualizacao)}`
    : `Criada em ${formatarData(tarefa.data_criacao)}`;
  conteudo.append(tags, criar('p', 'data', data));

  const acoes = criar('div', 'acoes');
  const editar = botao('Editar', '', () => abrirEdicao(tarefa));
  editar.setAttribute('aria-label', `Editar ${tarefa.titulo}`);
  const remover = botao('Excluir', 'excluir', () => excluir(tarefa));
  remover.setAttribute('aria-label', `Excluir ${tarefa.titulo}`);
  acoes.append(editar, remover);

  item.append(marcar, conteudo, acoes);
  return item;
}

function parametros() {
  const [ordenarPor, ordem] = $('ordenacao').value.split(' ');
  const busca = new URLSearchParams({
    ordenar_por: ordenarPor, ordem, pagina, limite: LIMITE,
  });
  const concluida = document.querySelector('[name=concluida]:checked').value;
  const titulo = $('busca').value.trim();
  if (concluida) busca.set('concluida', concluida);
  if (titulo) busca.set('titulo', titulo);
  if (tagAtiva) busca.set('tag', tagAtiva);
  return busca;
}

async function carregar() {
  const estaBusca = ++ultimaBusca;
  const busca = parametros();
  let dados;
  try {
    dados = await api(`?${busca}`);
  } catch (erro) {
    if (estaBusca === ultimaBusca) avisar(erro.message);
    return;
  }
  // chegou atrasada: já existe uma busca mais nova
  if (estaBusca !== ultimaBusca) return;

  const paginas = Math.max(1, Math.ceil(dados.total / LIMITE));
  if (pagina > paginas) { // a última tarefa da página foi excluída
    pagina = paginas;
    await carregar();
    return;
  }

  const filtrando = ['concluida', 'titulo', 'tag'].some((f) => busca.has(f));
  const vazio = filtrando
    ? 'Nenhuma tarefa com esses filtros.'
    : 'A folha está em branco. Crie a primeira tarefa no formulário.';
  $('lista').replaceChildren(
    ...(dados.total
      ? dados.tarefas.map(desenharTarefa)
      : [criar('li', 'vazio', vazio)]),
  );
  $('resumo').textContent =
    dados.total === 1 ? '1 tarefa' : `${dados.total} tarefas`;
  $('limpar-tag').hidden = !tagAtiva;
  $('limpar-tag').textContent = `Tirar filtro da tag ${tagAtiva}`;
  $('paginas').hidden = paginas === 1;
  $('pagina-atual').textContent = `Página ${pagina} de ${paginas}`;
  $('anterior').disabled = pagina === 1;
  $('proxima').disabled = pagina === paginas;
}

function recarregarDoInicio() {
  pagina = 1;
  avisar();
  return carregar();
}

function filtrarPorTag(tag) {
  tagAtiva = tag;
  recarregarDoInicio();
}

function irPara(novaPagina) {
  pagina = novaPagina;
  avisar();
  carregar();
}

// faz uma mudança na API e redesenha a lista, dando certo ou não
async function mudar(acao) {
  avisar();
  let erroMensagem = '';
  try {
    await acao();
  } catch (erro) {
    erroMensagem = erro.message;
  }
  await carregar();
  if (erroMensagem) avisar(erroMensagem);
  return !erroMensagem;
}

function corpo({ titulo, descricao, tags, concluida }) {
  return JSON.stringify({ titulo, descricao, tags, concluida });
}

async function concluir(tarefa, caixa, item) {
  const concluida = caixa.checked;
  caixa.disabled = true;
  item.classList.toggle('concluida', concluida);
  await mudar(async () => {
    await api(`/${tarefa.id}`, {
      method: 'PUT', body: corpo({ ...tarefa, concluida }),
    });
    if (emEdicao?.id === tarefa.id) emEdicao.concluida = concluida;
    // deixa o risco terminar antes de redesenhar
    await new Promise((resolver) => { setTimeout(resolver, 350); });
  });
}

async function excluir(tarefa) {
  if (!window.confirm(`Excluir "${tarefa.titulo}"? Não dá para desfazer.`)) {
    return;
  }
  if (emEdicao?.id === tarefa.id) fecharEdicao();
  await mudar(() => api(`/${tarefa.id}`, { method: 'DELETE' }));
}

function abrirEdicao(tarefa) {
  emEdicao = { ...tarefa };
  $('form-titulo').textContent = 'Editar tarefa';
  $('enviar').textContent = 'Salvar alterações';
  $('cancelar').hidden = false;
  $('titulo').value = tarefa.titulo;
  $('descricao').value = tarefa.descricao;
  $('tags').value = tarefa.tags.join(', ');
  $('titulo').focus();
}

function fecharEdicao() {
  emEdicao = null;
  $('formulario').reset();
  $('form-titulo').textContent = 'Nova tarefa';
  $('enviar').textContent = 'Criar tarefa';
  $('cancelar').hidden = true;
}

$('formulario').addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const titulo = $('titulo').value.trim();
  if (!titulo) {
    $('titulo').value = '';
    $('titulo').reportValidity();
    return;
  }
  const tags = $('tags').value.split(',').map((t) => t.trim()).filter(Boolean);
  const dados = {
    titulo,
    descricao: $('descricao').value.trim(),
    tags: [...new Set(tags)],
    concluida: emEdicao?.concluida ?? false,
  };
  const id = emEdicao?.id;
  $('enviar').disabled = true;
  const deuCerto = await mudar(() => (id
    ? api(`/${id}`, { method: 'PUT', body: corpo(dados) })
    : api('', { method: 'POST', body: corpo(dados) })));
  $('enviar').disabled = false;
  // com erro, o texto digitado continua no formulário
  if (deuCerto) {
    fecharEdicao();
    $('titulo').focus();
  }
});

$('cancelar').addEventListener('click', fecharEdicao);
$('limpar-tag').addEventListener('click', () => filtrarPorTag(''));
$('anterior').addEventListener('click', () => irPara(pagina - 1));
$('proxima').addEventListener('click', () => irPara(pagina + 1));
$('filtros').addEventListener('submit', (evento) => evento.preventDefault());
$('filtros').addEventListener('change', (evento) => {
  if (evento.target !== $('busca')) recarregarDoInicio();
});

let espera;
$('busca').addEventListener('input', () => {
  clearTimeout(espera);
  espera = setTimeout(recarregarDoInicio, 250);
});

carregar();
