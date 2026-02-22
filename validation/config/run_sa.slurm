#!/bin/bash
#SBATCH -J naca0012_sa
#SBATCH -p amd_512
#SBATCH -N 1
#SBATCH -n 48
#SBATCH -o naca0012_sa_%j.out
#SBATCH -e naca0012_sa_%j.err
#SBATCH --time=04:00:00

#=============================================================================
# NACA0012 SA validation: 4 cases x 12 cores = 48 cores
#=============================================================================

source /public3/soft/modules/module.sh
module load gcc/12.2
module load mpi/openmpi/4.1.5-gcc12.2

SU2_RUN=/public3/home/m6s001303/su2-turbcalib/bin
WORKDIR=/public3/home/m6s001303/HPC_BM/validation/naca0012
MESH=$WORKDIR/mesh/NACA0012.su2

echo "=== NACA0012 SA Validation ==="
echo "Start: $(date)"
echo "Nodes: $SLURM_NODELIST"
echo ""

# Run 4 SA cases in parallel (12 cores each)
cd $WORKDIR/sa_default
mpirun -n 12 $SU2_RUN/SU2_CFD naca0012_sa_default.cfg > run.log 2>&1 &
PID1=$!

cd $WORKDIR/sa_random1
mpirun -n 12 $SU2_RUN/SU2_CFD naca0012_sa_random1.cfg > run.log 2>&1 &
PID2=$!

cd $WORKDIR/sa_random2
mpirun -n 12 $SU2_RUN/SU2_CFD naca0012_sa_random2.cfg > run.log 2>&1 &
PID3=$!

cd $WORKDIR/sa_random3
mpirun -n 12 $SU2_RUN/SU2_CFD naca0012_sa_random3.cfg > run.log 2>&1 &
PID4=$!

# Wait for all
wait $PID1; echo "sa_default: exit=$?"
wait $PID2; echo "sa_random1: exit=$?"
wait $PID3; echo "sa_random2: exit=$?"
wait $PID4; echo "sa_random3: exit=$?"

echo ""
echo "=== All done ==="
echo "End: $(date)"

# Print final CL/CD from each case
for d in sa_default sa_random1 sa_random2 sa_random3; do
    echo ""
    echo "--- $d ---"
    tail -1 $WORKDIR/$d/history.csv
done
