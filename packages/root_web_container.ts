/**
 * Web DI container — live client aggregate (AES root layer).
 *
 * Wires `createClientAggregate` from the client feature folder so that
 * surface components receive a real `IClientAggregate` instead of null stubs.
 */

import { createClientAggregate } from "./client/src/root_client_container.js";
import type { IClientAggregate } from "./shared/src/client/contract_client_aggregate.js";
import type { ClientContainerConfig } from "./client/src/root_client_container.js";

export interface WebDependencies {
  readonly client: IClientAggregate;
}

export function createWebDependencies(
  config?: ClientContainerConfig,
): WebDependencies {
  return {
    client: createClientAggregate(config),
  };
}
