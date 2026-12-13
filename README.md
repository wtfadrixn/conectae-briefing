# Conectaê Briefing

App local em Python que transforma uma conversa de atendimento em um briefing revisável. O briefing separa o pedido, os requisitos mencionados, as perguntas em aberto e os próximos passos sugeridos, antes de virar orçamento. Há uma interface no navegador (`web.py` + `index.html`) e uma CLI (`briefing.py`) que gera Markdown.

> Este é mais um projeto prático do meu portfólio, desenvolvido para demonstrar habilidades adquiridas no curso **Cisco Introduction to Modern AI**, incluindo integração com modelos de IA, engenharia de instruções, respostas estruturadas, validação e revisão humana.

## Testar no Windows

Extraia o ZIP e abra `iniciar.bat`. O inicializador procura Python 3.10 ou superior.
Se precisar instalar, ele baixa o Python 3.13 pelo WinGet e abre o menu na mesma
execução. A instalação exige internet e o WinGet do Instalador de Aplicativo do
Windows. O projeto usa apenas a biblioteca padrão do Python, então dispensa
instalação com pip.

1. **Abrir a interface no navegador** inicia o servidor local (`web.py`, só em `127.0.0.1`) e abre a página. Feche a janela do terminal para encerrar.
2. **Ver demonstração no terminal, sem chave** mostra um briefing de exemplo, sem envio de dados.
3. **Gerar briefing no terminal com a Groq** lê `exemplo.txt` e requer as variáveis de ambiente da seção abaixo. Edite esse arquivo para testar outra conversa.

## Interface

- Esquerda: cole a **Conversa do cliente** (até 12.000 caracteres) e use **Gerar briefing**. **Ver exemplo** preenche a conversa e o briefing com dados locais, sem chamar a Groq.
- Direita: **Briefing em revisão** com quatro seções editáveis (uma linha por item). **Copiar briefing** junta o conteúdo editado em Markdown.
- Se houver erro, o texto colado e o briefing já exibido são mantidos, e a mensagem diz o que corrigir (variável faltando, chave recusada, limite, resposta inválida).
- A conversa só sai do computador ao usar **Gerar briefing**, e vai para a Groq.

Para usar a Groq na interface, defina `GROQ_API_KEY` e `GROQ_MODEL` **antes** de abrir o `iniciar.bat`: nas variáveis de ambiente do usuário, ou no PowerShell de onde você vai rodar `.\iniciar.bat` (clique duplo não enxerga variáveis de uma sessão do PowerShell).

A logo e os favicons (16 e 32 px) ficam em `assets/` e são servidos por `web.py`.

O servidor expõe `GET /api/exemplo` e `POST /api/briefing` (`{"transcricao": "..."}`). A resposta traz `briefing` (listas por seção: `pedido`, `requisitos`, `pendencias`, `proximos_passos`) e `markdown`. Para outra porta: `python web.py --porta 9000`. Para não abrir o navegador: `--sem-navegador`.

## Rodar no Windows

Use Python 3.10 ou superior. Configure no PowerShell as variáveis `GROQ_API_KEY` e `GROQ_MODEL` com sua chave e um modelo disponível na sua conta que aceite saída em modo JSON. Depois execute:

```powershell
python briefing.py exemplo.txt
```

Para salvar, use `python briefing.py exemplo.txt > briefing.md`. A entrada é enviada à Groq. Remova dados pessoais da transcrição antes de enviar. O programa recebe texto e a transcrição do áudio é uma etapa anterior.

## O que o projeto demonstra

Projeto prático para **Cisco Introduction to Modern AI**. Demonstra integração com uma API de IA, instruções estruturadas, validação da resposta e revisão humana.

Também demonstra cuidados importantes para aplicações de IA: a transcrição é tratada como dado, a resposta precisa seguir uma estrutura definida, informações ausentes não podem ser inventadas e o resultado permanece editável antes de qualquer uso profissional. O projeto é educacional e independente, sem afiliação oficial com a Cisco ou com a Groq.

Use `exemplo.txt` para avaliar a saída. Ela deve listar fotos, horários e contato como pedidos confirmados, registrar reserva como decisão em aberto e perguntar sobre orçamento e prazo. Compare o resultado com a transcrição e corrija qualquer detalhe inferido antes de usar no orçamento.
