% F342: raise in a footer; translate inside with-dimensions
\version "2.24.0"
\paper { oddFooterMarkup = \markup \column { \raise #3 "raised" \with-dimensions #'(0 . 0) #'(0 . 0) \translate #'(5 . 0) "moved" } }
{ c'1 }
