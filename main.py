import asyncio
import os
from temporalio.client import Client, TLSConfig
from typing import Dict

TEMPORAL_CLOUD_ADDRESS = os.getenv("TEMPORAL_CLOUD_ADDRESS")
TEMPORAL_CLOUD_NAMESPACE = os.getenv("TEMPORAL_CLOUD_NAMESPACE")
TEMPORAL_CLOUD_CERT_PATH = os.getenv("TEMPORAL_CLOUD_CERT_PATH")
TEMPORAL_CLOUD_KEY_PATH = os.getenv("TEMPORAL_CLOUD_KEY_PATH")

async def main():
    with open(TEMPORAL_CLOUD_CERT_PATH, "rb") as f:
        client_cert = f.read()
    with open(TEMPORAL_CLOUD_KEY_PATH, "rb") as f:
        client_private_key = f.read()

    client = await Client.connect(
        TEMPORAL_CLOUD_ADDRESS,
        namespace=TEMPORAL_CLOUD_NAMESPACE,
        tls=TLSConfig(
            client_cert=client_cert,
            client_private_key=client_private_key
        ),
    )

    wfs: Dict[str, str] = {}

    async for exc in client.list_workflows():
        if exc.workflow_type not in wfs:
            wfs[exc.workflow_type] = exc.id

    for type, id in sorted(wfs.items()):
        handle = client.get_workflow_handle(workflow_id=id)
        start_event = await handle.fetch_history()
        if not start_event or not start_event.events:
            print(f"{type}\tERROR\tmissing WorkflowExecutionStarted for {id}")
            continue
        if not start_event.events[0]:
            print(f"{type}\tERROR\tbad WorkflowExecutionStarted for {id}")
            continue
        if not start_event.events[0].workflow_execution_started_event_attributes:
            print(f"{type}\tERROR\tmissing `workflow_execution_started_event_attributes` for {id}")
            continue
        if not start_event.events[0].workflow_execution_started_event_attributes.input:
            print(f"{type}\tERROR\tmissing `input` for {id}")
            continue
        if len(start_event.events[0].workflow_execution_started_event_attributes.input.payloads) <= 0:
            print(f"{type}\tERROR\tmissing `payloads` for {id}")
            continue
            
        payload = start_event.events[0].workflow_execution_started_event_attributes.input.payloads[0]

        # NOTE: this is where you would need to potentially apply your own logic
        if payload.metadata.get("encoding") == b"binary/encrypted" and payload.metadata.get("encryption-cipher") is not None:
            print(f"{type}\tSUCCESS\t{payload.metadata.get("encryption-cipher").decode("utf-8")}")
        else:
            print(f"{type}\tFAILED")


if __name__ == "__main__":
    asyncio.run(main())
