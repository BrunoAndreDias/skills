failures, delays and the world around the code

List every operation in the change that can fail, be refused, be slow, or happen twice: each request, storage read or write, file operation, child process, parse, permission, background job. Take each one through three cases.

It fails. Which state or screen had already changed, and what puts it back? Does the next operation still work, or is a rejected promise, a lock or a flag left behind? Does the reason reach the user where they are looking? It is slow. The user acts again, leaves or closes, and replies land late or in another order. It comes back. Does the work that was waiting run, once?

Then check what the code takes for granted about where it runs: environment variables inherited from whatever started it, the working directory, a file or branch or stored record made before this change, another process using the same file, an older copy of the code still running.
