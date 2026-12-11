#!/bin/bash
# backend_id: slurm_cpu
# runtime_status: stable
#SBATCH -p {cluster.partition}
#SBATCH -N {cluster.nodes}
#SBATCH --cpus-per-task={cluster.cpus_per_task}
#SBATCH --ntasks-per-node={cluster.ntasks_per_node}
#SBATCH -J {script.job_name}
#SBATCH --time={cluster.time_limit}
#SBATCH --mem={cluster.memory}
#SBATCH -o logs/%j.out
#SBATCH -e logs/%j.err

echo "START TIME: $(date)"
if [ -r /etc/profile ]; then
    source /etc/profile
fi
if [ -r /etc/profile.d/modules.sh ]; then
    source /etc/profile.d/modules.sh
fi
{overlay.setup}

export ONESCIENCE_DATASETS_DIR={env_vars.ONESCIENCE_DATASETS_DIR}
export ONESCIENCE_MODELS_DIR={env_vars.ONESCIENCE_MODELS_DIR}

##### Show env #####
command -v {runtime.python}

##### CPU backend does not need accelerator visibility #####
{backend.device_visibility_export}

export OMP_NUM_THREADS={cluster.cpus_per_task}

{script.startup_guard}
# onescience:training-entry
{runtime.python} {script.code_path}
