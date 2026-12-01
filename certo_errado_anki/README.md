# Certo ou Errado — revisão automática

Extensão para o Anki Desktop. Na frente dos cartões com campo `Back` contendo somente `Certo` ou `Errado`, apresenta as duas alternativas. Aceita maiúsculas, minúsculas, espaços e formatação HTML simples. O verso mostra o resultado e a resposta escolhida; **Próxima questão** registra a revisão.

As alternativas utilizam o seletor `div[role="group"][aria-label="Resposta da questão"]`, compatível com o estilo do modelo da nota. Se a nota não definir esse estilo, a extensão oferece um visual compacto semelhante.

Na frente, clique em uma alternativa ou pressione **C** para Certo ou **E** para Errado. Após ver o resultado, pressione **Espaço** para registrar e ir à próxima questão. Enquanto a frente de um cartão Certo/Errado estiver aberta, o botão **Editar** continua disponível. Nos demais cartões, E mantém a função original do Anki.

- Acerto: registra **Bom** e agenda para 180 dias.
- Erro: registra **De novo** e agenda uma etapa de aprendizagem/reaprendizagem de 1 minuto.
- Cartões cujo `Back` não seja exatamente um desses valores, cartões sem o campo e baralhos filtrados continuam com o fluxo normal do Anki.
- Na frente dos cartões Certo/Errado, o rodapé exibe a contagem de revisões sem o botão **Mostrar resposta**. O verso só abre após a escolha de uma alternativa.
- No verso do modelo Basic, questões de prova no bloco **Outras Questões**, como `(IESES - TJ-PA) ... (CERTO)`, aparecem em azul-claro. A pergunta aberta conserva a cor definida no modelo.
- O intervalo de 180 dias é fixo, inclusive para cartões em revisão, independentemente das opções de graduação. A extensão mantém o histórico e o comando Desfazer do Anki. O comportamento de cartão sanguessuga, incluindo suspensão, continua ativo e pode impedir a reapresentação em 1 minuto.
- O Anki pode acrescentar alguns segundos aleatórios à etapa de 1 minuto. Um cartão em aprendizagem também pode reaparecer antes ou depois conforme o limite de antecipação e o momento de virada do dia configurados no Anki.

## Instalação

Copie a pasta `certo_errado_anki` para `%APPDATA%\Anki2\addons21\` e reinicie o Anki. A extensão atua somente no Anki para computador; extensões não são sincronizadas com o AnkiWeb ou AnkiDroid. Para desativar, use Ferramentas → Extensões e reinicie o Anki.

Testado para a API do Anki 26.9.4. Antes de estudar cartões importantes com uma extensão nova, faça um backup da coleção e teste alguns cartões, inclusive um acerto, um erro e o comando Desfazer.
