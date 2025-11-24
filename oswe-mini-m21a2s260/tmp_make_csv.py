with open('Project_A_BaselinePipeline/tests/data_small.csv','w') as f:
    f.write('id,value\n')
    for i in range(100):
        f.write(f"{i},{i}.0\n")
print('written')
