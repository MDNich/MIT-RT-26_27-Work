import com.google.inject.AbstractModule;
import com.google.inject.Guice;
import com.google.inject.util.Modules;
import info.openrocket.core.database.motor.MotorDatabase;
import info.openrocket.core.database.motor.ThrustCurveMotorSetDatabase;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.file.GeneralRocketSaver;
import info.openrocket.core.file.motor.RASPMotorLoader;
import info.openrocket.core.models.wind.WindModelType;
import info.openrocket.core.plugin.PluginModule;
import info.openrocket.core.rocketcomponent.Parachute;
import info.openrocket.core.rocketcomponent.DeploymentConfiguration.DeployEvent;
import info.openrocket.core.simulation.*;
import info.openrocket.core.startup.Application;
import info.openrocket.swing.startup.GuiModule;
import java.nio.file.*;
import java.io.PrintWriter;
import java.util.*;
import static info.openrocket.core.simulation.FlightDataType.*;

/** Native OpenRocket simulations; no custom flight physics or trajectory correction. */
public final class VelocityCases {
    private static String csv(Object value) {
        return "\"" + String.valueOf(value).replace("\"", "\"\"") + "\"";
    }
    private static double at(FlightDataBranch b, FlightDataType type, int i) {
        return b.get(type).get(i);
    }
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.US);
        Path root = Path.of(args[0]);
        var database = new ThrustCurveMotorSetDatabase();
        System.setProperty("openrocket.bypass.presets", "true");
        System.setProperty("openrocket.bypass.motors", "true");
        var gui = new GuiModule();
        Application.setInjector(Guice.createInjector(Modules.override(gui).with(new AbstractModule() {
            @Override protected void configure() {
                bind(ThrustCurveMotorSetDatabase.class).toInstance(database);
                bind(MotorDatabase.class).toInstance(database);
            }
        }), new PluginModule()));
        gui.startLoader();
        var expected = Map.of("N_sustainer_1.eng", "b4f5e1da1fffc83ce91a3cc3210fb1e7",
                              "O_booster_1_CF.eng", "b638b242d44557f3bccc925a1d4fcd59");
        for (var item : expected.entrySet()) {
            Path file = root.resolve("inputs").resolve(item.getKey());
            try (var stream = Files.newInputStream(file)) {
                var definitions = new RASPMotorLoader().load(stream, file.getFileName().toString());
                if (definitions.size() != 1) throw new IllegalStateException("Motor count " + file);
                var motor = definitions.get(0).build();
                if (!motor.getDigest().equals(item.getValue())) throw new IllegalStateException("Motor digest " + file);
                database.addMotor(motor);
                System.out.println("VERIFIED MOTOR " + motor.getDesignation() + " " + motor.getDigest());
            }
        }
        try (var events = new PrintWriter(Files.newBufferedWriter(root.resolve("results/events.csv")));
             var summary = new PrintWriter(Files.newBufferedWriter(root.resolve("results/native_summary.csv")));
             var warnings = new PrintWriter(Files.newBufferedWriter(root.resolve("results/warnings.txt")))) {
            events.println("case_id,branch,time_s,event,source,detail");
            summary.println("case_id,wind_fts,parachutes_enabled,samples,landing_time_s,apogee_m,max_total_mps,max_lateral_mps,min_vertical_mps,max_vertical_mps,landing_total_mps,landing_lateral_mps,landing_vertical_mps,landing_east_m,landing_north_m,launch_mass_kg,landing_mass_kg");
            for (int windFts : new int[]{0, 30}) for (boolean recovery : new boolean[]{false, true}) {
                String id = String.format("wind_%02d_fts_parachute_%s", windFts, recovery ? "on" : "off");
                var loader = new GeneralRocketLoader(root.resolve("inputs/current_configuration.ork").toFile());
                var doc = loader.load();
                if (!loader.getWarnings().isEmpty()) throw new IllegalStateException("Loader warnings " + loader.getWarnings());
                var sim = doc.getSimulation(0);
                sim.setName(id);
                var cfg = sim.getActiveConfiguration();
                if (!sim.getSimulationExtensions().isEmpty() || cfg.getActiveMotors().size() != 2)
                    throw new IllegalStateException("Unexpected configuration");
                int chutes = 0;
                for (var component : cfg.getRocket()) {
                    if (component instanceof Parachute chute && chute.getStageNumber() == 0) {
                        var deployment = chute.getDeploymentConfigurations().get(cfg.getFlightConfigurationID()).clone();
                        if (chute.getName().equals("S_Drogue")) {
                            deployment.setDeployEvent(recovery ? DeployEvent.APOGEE : DeployEvent.NEVER);
                            deployment.setDeployDelay(1.5);
                        } else if (chute.getName().equals("S_MainParachute")) {
                            deployment.setDeployEvent(recovery ? DeployEvent.ALTITUDE : DeployEvent.NEVER);
                            deployment.setDeployAltitude(457.2);
                            deployment.setDeployDelay(0);
                        } else throw new IllegalStateException("Unexpected sustainer parachute");
                        chute.getDeploymentConfigurations().set(cfg.getFlightConfigurationID(), deployment);
                        System.out.printf("%s RECOVERY %s D=%.6f m Cd=%.6f %s%n", id, chute.getName(), chute.getDiameter(), chute.getCD(), deployment);
                        chutes++;
                    }
                }
                if (chutes != 2) throw new IllegalStateException("Expected two sustainer chutes");
                var opts = sim.getOptions();
                opts.setRandomSeed(12345);
                opts.setWindModelType(WindModelType.AVERAGE);
                opts.getAverageWindModel().setAverage(windFts * 0.3048);
                opts.getAverageWindModel().setDirection(Math.PI / 2);
                opts.getAverageWindModel().setStandardDeviation(0);
                System.out.printf("RUN %s timestep=%.6f maxTime=%.6f finiteWing=%s%n", id, opts.getTimeStep(), opts.getMaxSimulationTime(), opts.isFiniteWingFins());
                sim.simulate();
                var data = sim.getSimulatedData();
                FlightDataBranch b = null;
                for (var branch : data.getBranches()) {
                    if (branch.getName().equals("Sustainer")) b = branch;
                    for (var e : branch.getEvents()) events.printf("%s,%s,%.12g,%s,%s,%s%n", id, csv(branch.getName()), e.getTime(), e.getType().name(), csv(e.getSource() == null ? "" : e.getSource().getName()), csv(e.getData() == null ? "" : e.getData()));
                }
                events.flush();
                warnings.println(id + ": " + data.getWarningSet()); warnings.flush();
                if (b == null || b.getLastEvent(FlightEvent.Type.GROUND_HIT) == null || b.getLastEvent(FlightEvent.Type.SIM_ABORT) != null)
                    throw new IllegalStateException("Incomplete sustainer flight " + id);
                long deployments = b.getEvents().stream().filter(e -> e.getType() == FlightEvent.Type.RECOVERY_DEVICE_DEPLOYMENT).count();
                if (deployments != (recovery ? 2 : 0)) throw new IllegalStateException("Recovery events " + id);
                Path csvFile = root.resolve("results").resolve(id + ".csv");
                try (var out = new PrintWriter(Files.newBufferedWriter(csvFile))) {
                    out.println("time_s,total_velocity_mps,lateral_velocity_mps,vertical_velocity_mps,total_velocity_fts,lateral_velocity_fts,vertical_velocity_fts,east_velocity_mps,north_velocity_mps,altitude_agl_m,east_position_m,north_position_m,mass_kg");
                    for (int i = 0; i < b.getLength(); i++) {
                        double t = at(b,TYPE_TIME,i), v = at(b,TYPE_VELOCITY_TOTAL,i), h = at(b,TYPE_VELOCITY_XY,i), z = at(b,TYPE_VELOCITY_Z,i);
                        out.printf("%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g%n", t,v,h,z,v/.3048,h/.3048,z/.3048,at(b,TYPE_VELOCITY_X,i),at(b,TYPE_VELOCITY_Y,i),at(b,TYPE_ALTITUDE,i),at(b,TYPE_POSITION_X,i),at(b,TYPE_POSITION_Y,i),at(b,TYPE_MASS,i));
                    }
                    if (out.checkError()) throw new java.io.IOException("CSV write failed");
                }
                int j = b.getLength()-1;
                summary.printf("%s,%d,%s,%d,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g%n",id,windFts,recovery,b.getLength(),at(b,TYPE_TIME,j),Collections.max(b.get(TYPE_ALTITUDE)),Collections.max(b.get(TYPE_VELOCITY_TOTAL)),Collections.max(b.get(TYPE_VELOCITY_XY)),Collections.min(b.get(TYPE_VELOCITY_Z)),Collections.max(b.get(TYPE_VELOCITY_Z)),at(b,TYPE_VELOCITY_TOTAL,j),at(b,TYPE_VELOCITY_XY,j),at(b,TYPE_VELOCITY_Z,j),at(b,TYPE_POSITION_X,j),at(b,TYPE_POSITION_Y,j),at(b,TYPE_MASS,0),at(b,TYPE_MASS,j));
                summary.flush();
                doc.getDefaultStorageOptions().setSaveSimulationData(true);
                new GeneralRocketSaver().save(root.resolve("results").resolve(id+".ork").toFile(),doc);
                System.out.printf("DONE %s points=%d landing=%.6f s apogee=%.6f m%n",id,b.getLength(),at(b,TYPE_TIME,j),Collections.max(b.get(TYPE_ALTITUDE)));
            }
        }
        System.exit(0);
    }
}
