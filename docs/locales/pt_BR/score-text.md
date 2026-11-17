# Texto e edição de partituras

Uma partitura é um arquivo de texto LilyPond `.ly`. O Euterpes usa esse texto como documento canônico e analisa um subconjunto compatível para criar seu modelo interno de partitura, usado na exibição e na reprodução. Assim, evita-se manter um modelo editável separado que possa divergir do arquivo.

## Modelo de edição

Abra ou escreva a partitura no editor de texto. A visualização ao vivo reflete o texto analisado; ela não é um editor de notação independente. Salvar preserva o texto escrito, em vez de regenerar o arquivo a partir da visualização. Se o analisador não compreender uma construção, sua representação na visualização ao vivo poderá ficar incompleta. Mantenha uma cópia de segurança do código-fonte antes de editar partituras importantes.

Uma estrutura mínima de partitura é:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Isto ilustra a notação LilyPond, mas não garante que todos os comandos ou construções sejam compatíveis com o analisador atual. Consulte `euterpes/resources/scores/welcome.ly`, incluído no projeto, para ver um exemplo.

## Gravação

O painel de partitura integrado oferece uma visualização interativa imediata. Quando o LilyPond está instalado, o aplicativo pode usá-lo para gerar uma visualização gravada. São renderizadores distintos: o painel ao vivo prioriza a resposta rápida, enquanto o LilyPond produz o resultado de qualidade para impressão.

## Compatibilidade e segurança

O Euterpes não implementa toda a linguagem LilyPond. Scheme complexo, gravadores personalizados e comandos não compatíveis talvez não sejam representados pelo analisador ao vivo. O código-fonte LilyPond pode executar código Scheme durante a compilação; portanto, não compile partituras de fontes não confiáveis sem antes analisá-las. Os importadores atuais e os formatos compatíveis ainda estão em desenvolvimento; consulte o aplicativo e os testes do repositório para saber o comportamento exato de uma cópia específica.
