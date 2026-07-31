def find_sum_of_even_frenquency (string):
    sum=0
    count=1
    for i in range(1,len(string)):
         if string[i]==string[i-1]:
            count+=1
         else:
             if count%2==0:
                sum+=count
         count=1
    if count%2==0:
        sum+=count
    return sum
input_string=input()
result=find_sum_of_even_frequency(string)
print(result)
print(result)
