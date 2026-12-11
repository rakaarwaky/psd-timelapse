/**
 * Protocol conformance test: verifies that mock implementations of all
 * psd protocols and IPsdAggregate can be defined and invoked.
 *
 * AES103 prefix: contract_
 */

import { describe, expect, it } from "vitest";
import type { IPsdAggregate } from "../../shared/src/psd/contract_psd_aggregate.js";
import type {
  IPsdValidateProtocol,
  IPsdLayerRearrangeProtocol,
  IPsdLayerVisibilityProtocol,
  IPsdLayerRemoveProtocol,
} from "../../shared/src/psd/contract_psd_protocol.js";
import type {
  PsdExecuteInput,
  PsdExecuteOutput,
  PsdDocumentVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";
import type {
  LayerIndexVO,
  LayerIdVO,
} from "../../shared/src/psd/taxonomy_psd_vo.js";

class MockValidate implements IPsdValidateProtocol {
  async validatePsdFile(_file: File) {
    return { valid: true, errors: [], summary: {}, layerCount: 0 };
  }
  validatePsdDocument(_document: PsdDocumentVO) {
    return { valid: true, errors: [], summary: {}, layerCount: 0 };
  }
  async parsePsdFile(_file: File) {
    return {
      width: 0,
      height: 0,
      layerCount: 0,
      layers: [],
    } as unknown as PsdDocumentVO;
  }
}

class MockRearrange implements IPsdLayerRearrangeProtocol {
  rearrangeLayers(
    _document: PsdDocumentVO,
    _fromIndex: LayerIndexVO,
    _toIndex: LayerIndexVO,
  ) {
    return { layers: [], layerCount: 0 } as unknown as PsdDocumentVO;
  }
}

class MockVisibility implements IPsdLayerVisibilityProtocol {
  toggleVisibility(
    _document: PsdDocumentVO,
    _layerId: LayerIdVO,
    _visible: boolean,
  ) {
    return { layers: [], layerCount: 0 } as unknown as PsdDocumentVO;
  }
}

class MockRemove implements IPsdLayerRemoveProtocol {
  removeLayer(_document: PsdDocumentVO, _layerId: LayerIdVO) {
    return { layers: [], layerCount: 0 } as unknown as PsdDocumentVO;
  }
}

class MockAggregate implements IPsdAggregate {
  async execute(_input: PsdExecuteInput): Promise<PsdExecuteOutput> {
    return { operation: "validate" };
  }
}

describe("Psd protocol and aggregate conformance", () => {
  it("instantiates and exercises all four subsystem protocol implementations", async () => {
    const validate = new MockValidate();
    const rearrange = new MockRearrange();
    const visibility = new MockVisibility();
    const remove = new MockRemove();

    const file = new File([], "test.psd");
    const fileResult = await validate.validatePsdFile(file);
    expect(fileResult.valid).toBe(true);

    const doc = { layers: [], layerCount: 0 } as never;
    expect(validate.validatePsdDocument(doc).valid).toBe(true);
    expect(
      (await validate.parsePsdFile(new File([], "a.psd"))).layerCount,
    ).toBe(0);
    expect(
      rearrange.rearrangeLayers(doc, { value: 0 }, { value: 1 }).layerCount,
    ).toBe(0);
    expect(
      visibility.toggleVisibility(doc, { value: "layer-0" }, false).layerCount,
    ).toBe(0);
    expect(remove.removeLayer(doc, { value: "layer-0" }).layerCount).toBe(0);
  });

  it("instantiates and exercises IPsdAggregate facade", async () => {
    const aggregate: IPsdAggregate = new MockAggregate();
    const out = await aggregate.execute({ operation: "validate" } as never);
    expect(out.operation).toBe("validate");
  });

  it("exposes all four protocol types as distinct interfaces", () => {
    expect(typeof MockValidate).toBe("function");
    expect(typeof MockRearrange).toBe("function");
    expect(typeof MockVisibility).toBe("function");
    expect(typeof MockRemove).toBe("function");
  });
});
