import { previewProjects, previewRuns } from "@/preview/mocks/previewData";
import type { PlanningRequest, PlanningRun, Project } from "@/preview/types/domain";

export interface PageResult<T> {
  items: T[];
  page: number;
  totalPages: number;
}

export interface PlanForgeService {
  getProjects(page?: number): Promise<PageResult<Project>>;
  getRuns(page?: number): Promise<PageResult<PlanningRun>>;
  preparePreviewRequest(request: PlanningRequest): Promise<void>;
}

// Preview-only adapter. Replace this object with the FastAPI client at integration time.
export const previewPlanForgeService: PlanForgeService = {
  async getProjects(page = 1) {
    return { items: previewProjects, page, totalPages: 1 };
  },
  async getRuns(page = 1) {
    return { items: previewRuns, page, totalPages: 1 };
  },
  async preparePreviewRequest(_request) {
    // Deliberately no network, persistence, execution or fake delay.
  },
};
