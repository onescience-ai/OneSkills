"""CPU-only VASPKIT symmetry smoke test on the shared DCU Slurm core."""

import pathlib

from adapters import CaseConfig, stage_files


APP_NAME = "vaspkit"
DEFAULT_SCRIPT_NAME = "vaspkit-verify.slurm"
PACKAGE_ENV_VAR = "VASPKIT_PACKAGE_DIR"
RESULTS = {"KPATH.in", "PRIMCELL.vasp", "HIGH_SYMMETRY_POINTS", "SYMMETRY",
           "INCAR", "POTCAR", "vaspkit-verify.log"}


def add_arguments(parser):
    parser.add_argument("--symprec", type=float, default=1e-5)


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("VASPKIT smoke test uses one DCU under the shared Slurm core")
    if not 0 < args.symprec <= 1:
        raise ValueError("--symprec must be in (0, 1]")
    binary = package / "bin" / "vaspkit"
    source = package / "examples" / "seek_kpath" / "GaAs_bulk" / "POSCAR"
    if not binary.is_file():
        raise ValueError(f"missing VASPKIT binary: {binary}")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a case directory outside the software package")
    if not args.case_dir:
        stage_files(case, {"POSCAR": source})
    if not (case / "POSCAR").is_file():
        raise ValueError(f"missing POSCAR in {case}")
    if args.case_dir and any((case / name).exists() for name in RESULTS) and not any(
            entry.name.startswith("slurm-") and entry.name.endswith(".out") for entry in case.iterdir()):
        raise ValueError("custom case contains outputs or INCAR/POTCAR without a prior Slurm log; use a clean dedicated case")
    return CaseConfig(case, "vaspkit", case / "POSCAR")


def environment_lines(args, env_path):
    return f"source {env_path}"


def runtime_lines():
    return ""


def is_result(name):
    return name in RESULTS


def launch(args, config, cpu_per_dcu):
    return f'''# Isolate VASPKIT's ~/.vaspkit lookup without touching the user's home.
VASPKIT_VERIFY_HOME=$(mktemp -d "${{TMPDIR:-/tmp}}/vaspkit-verify.XXXXXXXX")
trap 'rm -rf "$VASPKIT_VERIFY_HOME"' EXIT
export HOME="$VASPKIT_VERIFY_HOME"

# A case-local potential collection takes precedence over the bundled one.
for potential in LDA:potpaw PBE:potpaw_PBE64 GGA:potpaw_GGA; do
    kind=${{potential%%:*}}
    folder=${{potential#*:}}
    case_dir="$PWD/potpaw54/$folder"
    package_dir="$PACKAGE_DIR/potpaw54/$folder"
    if [[ -d "$case_dir" ]]; then
        selected="$case_dir"
    else
        selected="$package_dir"
    fi
    override="VASP_${{kind}}_PATH"
    selected="${{!override:-$selected}}"
    if [[ ! -d "$selected" ]]; then
        echo "Missing $kind potential directory: $selected" >&2
        exit 1
    fi
    ln -s "$selected" "$HOME/$kind"
    printf -v "${{kind}}_PATH" '%s' "$HOME/$kind"
done
export LDA_PATH PBE_PATH GGA_PATH
ln -s "$PACKAGE_DIR/utilities" "$HOME/utilities"
export VASPKIT_UTILITIES_PATH="$HOME/utilities"

awk -v lda="$LDA_PATH" -v pbe="$PBE_PATH" -v gga="$GGA_PATH" \\
    -v utilities="$VASPKIT_UTILITIES_PATH" '
    /^[[:space:]]*LDA_PATH[[:space:]]*=/ {{ print "LDA_PATH = " lda; next }}
    /^[[:space:]]*PBE_PATH[[:space:]]*=/ {{ print "PBE_PATH = " pbe; next }}
    /^[[:space:]]*GGA_PATH[[:space:]]*=/ {{ print "GGA_PATH = " gga; next }}
    /^[[:space:]]*VASPKIT_UTILITIES_PATH[[:space:]]*=/ {{ print "VASPKIT_UTILITIES_PATH = " utilities; next }}
    {{ gsub(/\\.FASLE\\.|\\.FLASE\\./, ".FALSE."); print }}
' "$PACKAGE_DIR/how_to_set_environment_variables" > "$HOME/.vaspkit"

srun --cpu-bind=cores "$PACKAGE_DIR/bin/vaspkit" -task 303 -symprec {args.symprec:g} > vaspkit-verify.log 2>&1
if grep -Eiq '(^|[[:space:]])(error:|fatal error|segmentation fault)' vaspkit-verify.log; then
    echo "VASPKIT reported an error; inspect vaspkit-verify.log" >&2
    exit 1
fi
test -s KPATH.in
test -s PRIMCELL.vasp
test -s HIGH_SYMMETRY_POINTS
test -s POTCAR
echo VASPKIT_SMOKE_OK'''
