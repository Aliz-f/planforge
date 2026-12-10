export interface Project {
  id: string;
  name: string;
  revision: number;
  acceptedRun: string;
  plannedTasks: number;
  estimatedHours: number;
  architecture: string;
}

export type RunOutcome = "Completed" | "Incomplete";
export type CaptureMode = "Detailed" | "Metadata only";

export interface PlanningRun {
  id: string;
  projectName: string;
  outcome: RunOutcome;
  elapsedSeconds: number;
  captureMode: CaptureMode;
  actionLabel: string;
  actionPath: string;
}

export interface PlanningRequest {
  context: "standalone" | "existing";
  projectId?: string;
  description: string;
  effortHours: number;
  criticReview: boolean;
  interactiveClarification: boolean;
  captureMode: CaptureMode;
}
