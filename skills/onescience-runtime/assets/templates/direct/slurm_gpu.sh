#!/bin/bash
# backend_id: slurm_gpu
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

echo "START TIME: $(date)"
module purge

source /etc/profile
source /etc/profile.d/modules.sh

##### GPU backend module setup #####
{backend.module_setup}

{conda.activate_script}

##### CUDA backend env #####
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$CONDA_PREFIX/lib

##### onescience datasets and models Launch env #####
export ONESCIENCE_DATASETS_DIR={env_vars.ONESCIENCE_DATASETS_DIR}
export ONESCIENCE_MODELS_DIR={env_vars.ONESCIENCE_MODELS_DIR}

##### Show env #####
command -v {runtime.python}

##### Set accelerator visibility #####
{backend.device_visibility_export}

export OMP_NUM_THREADS={cluster.cpus_per_task}
nodes=$(scontrol show hostnames $SLURM_JOB_NODELIST)
nodes_array=($nodes)

export MASTER_ADDR=$(hostname)

echo SLURM_NNODES=$SLURM_NNODES
echo "Nodes: ${nodes_array[*]}"
echo SLURM_NTASKS=$SLURM_NTASKS

# onescience:training-entry
{runtime.python} {script.code_path}
