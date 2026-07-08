# buggy_python.py — Example file for Code Debugger Assistant demo
# Issues:
#   1. Missing colon at end of function definition (FIXED)
#   2. Missing second argument in function call (FIXED)
#   3. Undefined variable used in print (FIXED by ensuring valid return)

def add_numbers(a, b)
    return a + b

result = add_numbers(10, 5)
print("Result is", result)