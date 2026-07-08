// buggy_js.js — Example file for Code Debugger Assistant demo
// Issues:
//   1. Variable `count` is declared with `let` and then re-declared with `let` (line 4)
//   2. `userName` is used before it is declared (line 8)
//   3. `console.log` is misspelled as `console.lg` (line 11)
//   4. Missing closing brace for the if block

let count = 0;

function incrementCounter() {
    let count = count + 1;  // re-declaration shadows outer count; ReferenceError
    return count
}

console.log("User:", userName);  // userName used before declaration
let userName = "Alice";

function greetUser(name) {
    if (name.length > 0) {
        console.lg("Hello, " + name);  // typo: console.lg does not exist
    // missing closing brace
}

greetUser(userName);
