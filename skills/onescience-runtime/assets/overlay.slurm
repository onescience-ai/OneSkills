#!/bin/bash
# backend_id: slurm_dcu
# runtime_status: stable
#SBATCH -p {cluster.partition}
#SBATCH -N {cluster.nodes}
#SBATCH --gres={cluster.gpu_type}:{cluster.gpus_per_node}
#SBATCH --cpus-per-task={cluster.cpus_per_task}
#SBATCH --ntasks-per-node={cluster.ntasks_per_node}
#SBATCH -J {script.job_name}
#SBATCH --time={cluster.time_limit}
#SBATCH --mem={cluster.memory}
#SBATCH -o logs/%j.out
#SBATCH -e logs/%j.err
#SBATCH --exclusive

set -e
echo "START TIME: $(date)"
if [ -r /etc/profile ]; then
    source /etc/profile
fi
if [ -r /etc/profile.d/modules.sh ]; then
    source /etc/profile.d/modules.sh
elif [ -r /usr/share/Modules/init/bash ]; then
    source /usr/share/Modules/init/bash
fi
{overlay.setup}

##### onescience datasets and models Launch env #####
export ONESCIENCE_DATASETS_DIR={env_vars.ONESCIENCE_DATASETS_DIR}
export ONESCIENCE_MODELS_DIR={env_vars.ONESCIENCE_MODELS_DIR}

##### Show env #####
command -v {runtime.python}

export OMP_NUM_THREADS={cluster.cpus_per_task}
nodes=$(scontrol show hostnames $SLURM_JOB_NODELIST)
nodes_array=($nodes)

export MASTER_ADDR=$(hostname)

echo SLURM_NNODES=$SLURM_NNODES
echo "Nodes: ${nodes_array[*]}"
echo SLURM_NTASKS=$SLURM_NTASKS

{runtime.python} -c 'import sys, torch; torch.cuda.init(); count = torch.cuda.device_count(); print("HIP", torch.version.hip, "visible DCUs", count, flush=True); sys.exit(0 if torch.version.hip and count >= int(sys.argv[1]) else "Requested DCUs are unavailable")' {cluster.gpus_per_node}
# onescience:training-entry
{runtime.python} {script.code_path}
