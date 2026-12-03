"""VASP inputs and runtime policy for the shared DCU Slurm executor."""

import shlex

from adapters import CaseConfig


APP_NAME = "vasp"
DEFAULT_SCRIPT_NAME = "vasp-verify.slurm"
PACKAGE_ENV_VAR = "VASP_PACKAGE_DIR"
INPUTS = ("INCAR", "POSCAR", "POTCAR", "KPOINTS")
RESULTS = frozenset((
    "OUTCAR", "OSZICAR", "vasprun.xml", "WAVECAR", "CHGCAR", "CONTCAR",
    "CHG", "DOSCAR", "EIGENVAL", "IBZKPT", "PCDAT", "PROCAR", "REPORT",
    "XDATCAR", "LOCPOT", "vaspout.h5", "vasp.out", "vasp.log",
))


def add_arguments(parser):
    parser.add_argument("--executable", choices=("vasp_std", "vasp_gam", "vasp_ncl"),
                        default="vasp_std")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--intel-module", default="compiler/intel/2021.3.0")
    parser.add_argument("--intelmpi-module", default="mpi/intelmpi/2021.3.0")


def configure(args, package):
    case = (args.case_dir or package / "case").resolve()
    if any(not (case / item).is_file() for item in INPUTS):
        raise ValueError(f"{case} must contain INCAR, POSCAR, POTCAR and KPOINTS")
    return CaseConfig(case, args.executable)


def environment_lines(args, env_path):
    modules = (args.mpi_module, args.intel_module, args.intelmpi_module)
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      *("module load " + shlex.quote(name) for name in modules),
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" CPATH="${CPATH:-}"',
                      f"source {env_path}"))


def runtime_lines():
    return "export I_MPI_FABRICS=shm\nexport HSA_FORCE_FINE_GRAIN_PCIE=1"


def is_result(name):
    return name in RESULTS


def launch(args, config, cpu_per_dcu):
    binding = " --tres-bind=gres/dcu:per_task:1" if args.dcus > 1 else ""
    return f'srun --cpu-bind=cores{binding} "$PACKAGE_DIR/bin/{config.executable}"'
