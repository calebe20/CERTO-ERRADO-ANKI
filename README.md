# Certo ou Errado para Anki

Extensão para o Anki Desktop que adiciona alternativas **Certo** e **Errado** aos cartões cujo campo `Back` contém o gabarito. O verso mostra o resultado, e o botão **Próxima questão** registra a revisão.

## Instalação

1. Baixe o [arquivo `.ankiaddon`](certo_errado_anki.ankiaddon?raw=true).
2. No Anki Desktop, abra **Ferramentas → Extensões → Instalar a partir de um arquivo** e selecione o arquivo baixado.
3. Reinicie o Anki.

## Uso

- Escolha uma alternativa com o mouse ou com **C** e **E**. No verso, use **Espaço** para registrar a resposta e avançar.
- Um acerto agenda o cartão para **180 dias**. Um erro agenda uma etapa de aprendizagem ou reaprendizagem de **1 minuto**.
- O [modelo Basic](tipo%20de%20cart%C3%A3o%20basic) inclui os arquivos da frente, do verso e do estilo. No bloco **Outras Questões**, a extensão destaca em azul-claro questões de prova com gabarito `(CERTO)` ou `(ERRADO)`.

Veja os [detalhes da extensão e do agendamento](certo_errado_anki/README.md).

## Resultados do EstudoPro

Importe o CSV de questões gerado pelo EstudoPro. O cartão recebe uma tag com o ID da questão. Para cartões antigos com enunciado único, reimporte o CSV atual no mesmo tipo Basic com a opção de atualizar notas existentes. A correspondência do CSV antigo é feita pelo primeiro campo, então confira manualmente cartões com frentes iguais ou editadas.

- **EstudoPro → Anki:** baixe os resultados no Banco de Questões. No Anki Desktop, use **Ferramentas → Resultados EstudoPro → Importar resultados do EstudoPro**.
- **Anki → EstudoPro:** no mesmo menu, exporte os resultados. O arquivo envia apenas o ID, a data e o acerto ou erro mais recente de cada questão vinculada. No site, use **Importar resultados do Anki**. O EstudoPro só aplica resultados a questões Certo/Errado vinculadas e existentes na sua conta.
- No navegador de cartões, busque `tag:estudopro::feita::erro` para localizar os erros, ou `tag:estudopro::questao::* -tag:estudopro::feita` para localizar as questões vinculadas ainda sem resultado. Para retirar cartões feitos da fila normal, selecione os resultados de `tag:estudopro::feita` e suspenda os cartões selecionados. Use `tag:estudopro::feita::acerto` se quiser deixar os erros na fila.

A troca de resultados atualiza as tags sem criar revisão nativa nem reagendar o cartão. Ao exportar, o complemento também atualiza as tags com as revisões feitas no Anki.
