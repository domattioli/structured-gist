# Good code leaf — fenced code under a node is one intact leaf

````text
- Release
    I. Build
        ↪ run once per tag
          ```sh
          # - this comment is longer than sixty-four columns, and it is not a node
          make dist && ls -la dist/
          ```
    II. Publish
        ↪ upload both files
````
