// buggy_java.java — Example file for Code Debugger Assistant demo
// Issues:
//   1. Class name does not match filename convention (class is `BuggyExample` but typical Java requires filename to match)
//   2. `main` method is missing `static` keyword (line 5)
//   3. Integer assigned to a String variable without conversion (line 7)
//   4. Missing semicolon on print statement (line 8)
//   5. `divide` method does not handle division by zero

public class BuggyExample {

    public void main(String[] args) {  // missing 'static'
        int number = 42;
        String message = number;  // int cannot be assigned directly to String
        System.out.println("Number is: " + message)  // missing semicolon

        System.out.println("Division: " + divide(10, 0));
    }

    public static int divide(int a, int b) {
        return a / b;  // ArithmeticException when b == 0
    }
}
