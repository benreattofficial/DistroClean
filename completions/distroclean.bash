# Bash completion script for distroclean

_distroclean_completion() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--scan --clean -i --interactive -y --yes --json --only-user --only-pkg --include-browsers --include-devtools --include-containers --version -h --help"

    if [[ ${cur} == -* ]] ; then
        COMPREPLY=( $(compgen -W "${opts}" -- ${cur}) )
        return 0
    fi
}

complete -F _distroclean_completion distroclean distroclean.py
