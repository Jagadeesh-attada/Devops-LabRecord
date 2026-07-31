def find_possible_n(a,x):
    possible_values=[]
    for n in range (1,x+1):
        z=x-(a*n)
        if z>0 and n%z==0:
            possible_values.append(n)
    if possible_values:
        print(*possible_values)
    else:
        print("none")
a,x=map(int,input().split())
find_possible_n(a,x)                    