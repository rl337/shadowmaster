#!/bin/bash

CMD="$1"
BUILDDIR="build"
STARTDIR=`pwd`
SRCDIR=$STARTDIR

run_astyle() {
    astyle \
        --delete-empty-lines \
        --align-pointer=type \
        --add-brackets \
        --add-one-line-brackets \
        --indent-classes \
        --indent-switches \
        --indent-cases \
        --indent-namespaces \
        --indent-labels \
        --indent-col1-comments \
        --pad-oper \
        --pad-header \
        --align-reference=name \
        "$@"

#        --attach-namespace \
#        --break-after-logical \
#        --attach-classes \
#        --attach-inlines \
#        --indent-preproc-define \
#        --indent-modifiers \
}

if [ ! -d "$BUILDDIR" ]; then
    echo "$BUILDDIR doesn't exist. forcing rebuild"
    CMD=rebuild
fi

if [ "X$CMD" == "Xrebuild" ]; then
    rm -rf "$BUILDDIR"
    mkdir -p "$BUILDDIR"
    (
        cd "$BUILDDIR"
        cmake "$STARTDIR"
        if [ $? -ne 0 ]; then
            echo "cmake failed"
            exit 1
        fi
    )
fi

DIRS="math tests testing"

if [ "X$CMD" == "Xastyle" ]; then
    for DIR in $DIRS; do
        run_astyle -r "$DIR/*.cpp"
        run_astyle -r "$DIR/*.h"
    done
fi

(
    cd build
    make
)

if [ "X$CMD" == "Xastyle" ]; then
    if [ $? -eq 0 ]; then
        find "$SRCDIR" -name '*.orig' | xargs -Ixxx rm -f xxx
    fi
fi
