// buggy_js.js — Example file for Code Debugger Assistant demo
// Issues:
//   1. Variable `count` is declared with `let` and then re-declared with `let` (line 4)
//   2. `userName` is used before it is declared (line 8)
//   3. `console.log` is misspelled as `console.lg` (line 11)
//   4. Missing closing brace for the if block

let count = 0;

function incrementCounter() {
    count = count + 1;  // assign to outer count variable, no re-declaration
    return count;
}

let userName = "Alice";

console.log("User:", userName);  // userName now declared before use

function greetUser(name) {
    if (name.length > 0) {
        console.log("Hello, " + name);  // fixed: console.log (was console.lg)
    }  // added closing brace for if block
}  // added closing brace for function

greetUser(userName);