#!/bin/bash
set -e
cd Project_A_BaselinePipeline
./setup.sh || true
cd ../Project_B_OptimizedPipeline
./setup.sh || true
cd ..
