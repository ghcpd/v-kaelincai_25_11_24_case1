import os
for root in ['Project_A_BaselinePipeline','Project_B_OptimizedPipeline']:
    d=os.path.join(root,'data'); os.makedirs(d, exist_ok=True)
    p=os.path.join(d,'big.csv')
    with open(p,'w') as f:
        f.write('id,value\n')
        for i in range(1000):
            f.write(f"{i%100},{i%100}.0\n")
print('wrote big.csv')
