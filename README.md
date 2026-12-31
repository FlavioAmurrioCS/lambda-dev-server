# lambda-dev-server

[![Tests](https://github.com/FlavioAmurrioCS/lambda-dev-server/actions/workflows/main.yaml/badge.svg?branch=main)](https://github.com/FlavioAmurrioCS/lambda-dev-server/actions/workflows/main.yaml?query=branch%3Amain)
[![PyPI - Version](https://img.shields.io/pypi/v/lambda-dev-server.svg)](https://pypi.org/project/lambda-dev-server)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/lambda-dev-server.svg)](https://pypi.org/project/lambda-dev-server)

A lightweight development server for AWS Lambda. `lambda-dev-server` emulates the
Lambda environment on your computer. It creates a Lambda event and context for
each HTTP request and passes them to your handler. Then it sends the parsed
response back. With hot reloading, you can develop and debug quickly.

Don't use it in production.

It works with handlers that use `aws-lambda-powertools`, and with handlers that
return a response such as `{"statusCode": 200, "body": "Hello World"}`.

## Table of contents

- [Installation](#installation)
- [Usage](#usage)
- [Debugging](#debugging)
- [Development without lambda-dev-server](#development-without-lambda-dev-server)
  - [With a local API](#with-a-local-api)
  - [With direct handler calls](#with-direct-handler-calls)
- [Development with lambda-dev-server](#development-with-lambda-dev-server)
- [License](#license)

## Installation

```sh
pip install lambda-dev-server
```

For hot reloading, install `uvicorn` as well:

```sh
pip install lambda-dev-server uvicorn
```

It needs Python 3.11 or newer. Version 0.0.8 is the last one that runs on Python
3.9 and 3.10.

## Usage

```sh
# Given a Lambda handler named handler in app.py
lambda-dev-server app.handler
```

## Debugging

To use the debugger in Visual Studio Code, add this configuration to
`launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python Debugger: Module",
      "type": "debugpy",
      "request": "launch",
      "module": "lambda_dev_server",
      "args": ["app.handler"]
    }
  ]
}
```

## Development without lambda-dev-server

### With a local API

This is the flow with `sam start-api`. You can use tools such as Postman or curl.

```mermaid
sequenceDiagram
    participant User as User
    participant API as API Gateway
    participant SAM as AWS SAM/Local API
    participant Lambda as AWS Lambda
    participant IDE as IDE/Debugger

    User->>SAM: Use `sam start-api` (Build App)
    SAM->>API: Start Local API (API Gateway)
    User->>API: Send Request (Postman or Curl)
    API->>Lambda: Forward Request to Lambda Handler
    Lambda->>Lambda: Process Event & Context
    Lambda->>API: Return Processed Response
    API->>User: Return Response to User

    Note over SAM: Requires Build Step & Template.yaml Updates
    Note over API, Lambda: No Hot Reloading, Debugger Not Attached
    Note over User: Can Use Postman or Curl with `sam start-api`
```

It has these drawbacks:

- **Build step:** `sam start-api` requires you to build the app and maintain a
  `template.yaml` file.
- **No hot reloading:** you restart the local API after each code change, which
  makes iteration slower.
- **No debugger:** debugging during development is more complex.

### With direct handler calls

In this flow you invoke the Lambda handler, or call it directly. You write the
event by hand before you send it to the function.

```mermaid
sequenceDiagram
    participant User as User
    participant Lambda as AWS Lambda
    participant IDE as IDE/Debugger

    User->>User: Manually Construct Event
    User->>Lambda: Invoke or Call Lambda Handler Directly
    Lambda->>Lambda: Process Event & Context (Handler Logic)
    Lambda->>User: Return Processed Response
    User->>User: View Response

    Note over User: Must Manually Create Event
    Note over Lambda: No API Gateway or Automatic Event Simulation
    Note over IDE: No Hot Reloading or Debugger Attach in this Flow
```

It has these drawbacks:

- **Events by hand:** you write each event yourself, which takes time and leads
  to mistakes.
- **No API Gateway:** nothing handles the routing or creates the events for you.
- **No hot reloading or debugger:** you can't easily attach a debugger or reload
  your code.

## Development with lambda-dev-server

`lambda-dev-server` calls your handler through a web server on your computer.

```mermaid
sequenceDiagram
    participant User as User
    participant Server as Lambda Dev Server
    participant Lambda as AWS Lambda Handler
    participant IDE as IDE/Debugger

    User->>Server: Run `lambda-dev-server` with Handler
    Server->>Server: Start Web Server (Uvicorn/WSGI)
    User->>Server: Send Request (Postman or Curl)
    Server->>Server: Simulate Lambda Event & Context
    Server->>Lambda: Call Lambda Handler with Event & Context
    Lambda->>Lambda: Process Event & Context (Handler Logic)
    Lambda->>Server: Return Response
    Server->>User: Return HTTP Response

    Note over Server: No Build Step Required
    Note over Server: Hot Reloading on Code Changes
    Note over IDE: Attachable Debugger
    Note over User: Use Postman or Curl to Call API
```

It has these benefits:

- **No build step:** it runs the handler directly, so you don't build the app or
  maintain a `template.yaml` file.
- **Hot reloading:** the server picks up your code changes right away.
- **Debugger:** you can attach a debugger to the running server.
- **Events and context:** the server creates the event and the Lambda context for
  each request.
- **Postman and curl:** you can test the handler like any other REST API.

## License

`lambda-dev-server` is distributed under the terms of the [MIT](LICENSE) license.
