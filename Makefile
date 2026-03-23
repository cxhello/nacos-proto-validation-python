PROTO_DIR := ../nacos-sdk-proto/proto
GEN_DIR := gen

.PHONY: generate clean test

generate:
	mkdir -p $(GEN_DIR)/common $(GEN_DIR)/config $(GEN_DIR)/naming
	python -m grpc_tools.protoc \
		--proto_path=$(PROTO_DIR) \
		--python_out=$(GEN_DIR) \
		--pyi_out=$(GEN_DIR) \
		--grpc_python_out=$(GEN_DIR) \
		$(PROTO_DIR)/nacos_grpc_service.proto
	python -m grpc_tools.protoc \
		--proto_path=$(PROTO_DIR) \
		--python_out=$(GEN_DIR) \
		--pyi_out=$(GEN_DIR) \
		$(PROTO_DIR)/common/common.proto \
		$(PROTO_DIR)/config/config_request.proto \
		$(PROTO_DIR)/config/config_response.proto \
		$(PROTO_DIR)/naming/instance.proto \
		$(PROTO_DIR)/naming/naming_request.proto \
		$(PROTO_DIR)/naming/naming_response.proto
	find $(GEN_DIR) -type d -exec touch {}/__init__.py \;
	# Fix cross-package imports for PYTHONPATH=. usage
	find $(GEN_DIR) -name '*.py' -exec sed -i '' \
		-e 's/^from naming import/from gen.naming import/g' \
		-e 's/^from common import/from gen.common import/g' \
		-e 's/^from config import/from gen.config import/g' \
		-e 's/^import naming\./import gen.naming./g' \
		-e 's/^import common\./import gen.common./g' \
		-e 's/^import config\./import gen.config./g' \
		-e 's/^import nacos_grpc_service_pb2/from gen import nacos_grpc_service_pb2/g' {} \;

clean:
	rm -rf $(GEN_DIR)

test:
	PYTHONPATH=. pytest -v tests/
