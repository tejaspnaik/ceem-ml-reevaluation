package org.ceemml.sim;

import org.cloudbus.cloudsim.UtilizationModel;

/** CPU utilisation of a task's cloudlet: its trace value for the 300 s window containing the given time. */
final class TraceUtilizationModel implements UtilizationModel {
    private final TaskSpec task;
    private final double interval;

    TraceUtilizationModel(TaskSpec task, double interval) {
        this.task = task;
        this.interval = interval;
    }

    @Override
    public double getUtilization(double time) {
        return task.demandAt(task.window(time, interval));
    }
}
