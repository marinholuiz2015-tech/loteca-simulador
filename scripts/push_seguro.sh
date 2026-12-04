#!/usr/bin/env bash
# Grava no main o commit desta rodada, mesmo se outra rotina gravou no meio do caminho.
# Junta as mudancas (rebase); se um arquivo der conflito que o "-X theirs" nao resolve, fica a versao DESTA
# rodada (sao arquivos gerados: a proxima rodada da outra rotina refaz o dela). Antes, um conflito deixava o
# repositorio travado e a rodada inteira era perdida (coleta de quinta, 03/12/2026 23:43 UTC).
set -u
for i in 1 2 3 4 5; do
  if git fetch -q origin main; then
    if ! git rebase -q -X theirs origin/main >/dev/null 2>&1; then
      for _ in 1 2 3 4 5 6 7 8 9 10; do
        conflitos=$(git diff --name-only --diff-filter=U)
        [ -z "$conflitos" ] && break
        for f in $conflitos; do
          git checkout --theirs -- "$f" 2>/dev/null && git add -- "$f" || git rm -q --cached -- "$f" 2>/dev/null || true
        done
        GIT_EDITOR=true git rebase --continue >/dev/null 2>&1 || true
      done
    fi
    if [ -d .git/rebase-merge ] || [ -d .git/rebase-apply ]; then
      git rebase --abort >/dev/null 2>&1 || true
    elif git push -q origin HEAD:main; then
      echo "gravado (tentativa $i)"
      exit 0
    fi
  fi
  sleep $((5 * i))
done
echo "nao consegui gravar depois de 5 tentativas"
exit 1
