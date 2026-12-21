Steps to update `person_pb2.py`

1. Use pip install `grpcio-tools`

2. cd into this directory and run
```
python -m grpc_tools.protoc --proto_path=. --python_out=. person.proto
```

3. Add license header to `person_pb2.py`
