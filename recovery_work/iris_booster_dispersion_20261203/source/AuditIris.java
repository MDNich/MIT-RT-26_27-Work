import com.google.inject.*;
import com.google.inject.util.Modules;
import jakarta.json.Json;
import info.openrocket.core.database.motor.*;
import info.openrocket.core.file.*;
import info.openrocket.core.file.motor.RASPMotorLoader;
import info.openrocket.core.material.Material;
import info.openrocket.core.masscalc.MassCalculator;
import info.openrocket.core.plugin.PluginModule;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import info.openrocket.core.startup.Application;
import info.openrocket.core.util.GeodeticComputationStrategy;
import info.openrocket.swing.startup.GuiModule;
import java.nio.file.*;
import java.io.PrintWriter;
import java.util.*;
import static info.openrocket.core.simulation.FlightDataType.*;

/** Extract actual booster mass and run an independent native OR recovery reference. */
public class AuditIris {
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.US);
        Path root = Path.of(args[0]);
        var db = new ThrustCurveMotorSetDatabase();
        System.setProperty("openrocket.bypass.presets", "true");
        System.setProperty("openrocket.bypass.motors", "true");
        var gui = new GuiModule();
        Application.setInjector(Guice.createInjector(Modules.override(gui).with(new AbstractModule() {
            protected void configure() {
                bind(ThrustCurveMotorSetDatabase.class).toInstance(db);
                bind(MotorDatabase.class).toInstance(db);
            }
        }), new PluginModule()));
        gui.startLoader();
        for (String name : Files.list(root.resolve("inputs")).map(x -> x.getFileName().toString()).filter(x -> x.endsWith(".eng")).sorted().toList()) {
            try (var f = Files.newInputStream(root.resolve("inputs/" + name))) {
                for (var def : new RASPMotorLoader().load(f, name)) db.addMotor(def.build());
            }
        }
        var loader = new GeneralRocketLoader(root.resolve("inputs/Iris-iteration5.ork").toFile());
        var doc = loader.load();
        System.out.println("Unused legacy configuration warnings: " + loader.getWarnings());
        // Latest (default) motor configuration; restore the component default recovery events.
        var sim = doc.getSimulation(1);
        var cfg = sim.getActiveConfiguration();
        boolean motorsResolved = cfg.getActiveMotors().size() == 2;
        if (motorsResolved) {
            var actual = new HashSet<String>();
            for (var motor : cfg.getActiveMotors()) actual.add(motor.getMotor().getDigest());
            if (!actual.equals(Set.of("066822f32352a554bc272a1a2ff5dc0e", "86c6facdbe79d4108b94d1620fd3ea9c")))
                throw new IllegalStateException("Current motor digest mismatch: " + actual);
        }
        var booster = cfg.clone(); booster.setOnlyStage(1); booster = booster.clone();
        var audit = new LinkedHashMap<String, Object>();
        audit.put("motors_resolved", motorsResolved);
        audit.put("selected_motors", cfg.getActiveMotors().stream().map(m -> Map.of("designation", m.getMotor().getDesignation(), "digest", m.getMotor().getDigest())).toList());
        audit.put("booster_structure_mass_kg", MassCalculator.calculateStructure(booster).getMass());
        audit.put("source_simulation", sim.getName());
        audit.put("configuration_id", cfg.getFlightConfigurationID().toString());
        audit.put("source_booster_burnout_mass_kg", MassCalculator.calculateBurnout(booster).getMass());
        audit.put("loader_warnings_for_unused_configurations", loader.getWarnings().toString());
        var chutes = new ArrayList<Object>();
        for (var component : cfg.getRocket()) {
            if (!(component instanceof Parachute chute) || chute.getStageNumber() != 1) continue;
            var original = chute.getDeploymentConfigurations().get(cfg.getFlightConfigurationID());
            var d = chute.getDeploymentConfigurations().getDefault().clone();
            var row = new LinkedHashMap<String,Object>();
            row.put("source_selected_deploy_event", original.getDeployEvent().name());
            row.put("name", chute.getName()); row.put("diameter_m", chute.getDiameter());
            row.put("cd", chute.getCD()); row.put("area_m2", chute.getArea());
            row.put("line_count", chute.getLineCount()); row.put("line_length_m", chute.getLineLength());
            row.put("fabric_kg_m2", chute.getMaterial().getDensity());
            row.put("component_mass_kg", chute.getComponentMass());
            row.put("mass_overridden", chute.isMassOverridden());
            row.put("override_mass_kg", chute.getOverrideMass());
            row.put("deploy_event", d.getDeployEvent().name()); row.put("deploy_delay_s", d.getDeployDelay());
            row.put("deploy_altitude_m", d.getDeployAltitude());
            chutes.add(row);
            chute.getDeploymentConfigurations().set(cfg.getFlightConfigurationID(), d);
            if (chute.getName().equals("Boost Main Parachute")) {
                chute.setCD(1.6); chute.setLineCount(6); chute.setLineLength(3.048);
                chute.setMaterial(Material.newMaterial(Material.Type.SURFACE, "1.1 oz/yd2 ripstop nylon", 1.1 * 0.028349523125 / (0.9144 * 0.9144), true));
            }
        }
        audit.put("source_booster_parachutes", chutes);
        booster = cfg.clone(); booster.setOnlyStage(1); booster = booster.clone();
        audit.put("updated_booster_burnout_mass_kg", MassCalculator.calculateBurnout(booster).getMass());
        audit.put("main_changes", "Cd=1.6, 6 lines of 3.048 m, 1.1 oz/yd2 fabric; original 2.441448 m diameter and existing component mass overrides retained");
        if (!motorsResolved) {
            Files.writeString(root.resolve("results/iteration5_structure_audit.json"), Json.createObjectBuilder(audit).build().toString()+"\n");
            System.out.println("STRUCTURE_AUDIT " + Json.createObjectBuilder(audit).build());
            System.exit(2);
        }
        var opts = sim.getOptions();
        opts.setRandomSeed(12345);
        opts.setLaunchLatitude(42.70416776971639); opts.setLaunchLongitude(-77.19029501648315);
        opts.setLaunchAltitude(268.603118896); opts.setISAAtmosphere(true);
        opts.setGeodeticComputation(GeodeticComputationStrategy.FLAT);
        opts.getAverageWindModel().setAverage(0); opts.getAverageWindModel().setStandardDeviation(0);
        opts.setWindModelType(info.openrocket.core.models.wind.WindModelType.AVERAGE);
        sim.simulate();
        FlightDataBranch b = null;
        for (var branch : sim.getSimulatedData().getBranches()) if (branch.getName().equals("Booster")) b = branch;
        if (b == null || b.getLastEvent(FlightEvent.Type.GROUND_HIT) == null || b.getLastEvent(FlightEvent.Type.SIM_ABORT) != null)
            throw new IllegalStateException("Incomplete native booster flight");
        audit.put("native_booster_apogee_m", Collections.max(b.get(TYPE_ALTITUDE)));
        audit.put("native_booster_landing_mass_kg", b.getLast(TYPE_MASS));
        audit.put("native_booster_landing_vertical_mps", b.getLast(TYPE_VELOCITY_Z));
        audit.put("native_warnings", sim.getSimulatedData().getWarningSet().toString());
        var events = new ArrayList<Object>();
        for (var e : b.getEvents()) events.add(Map.of("time_s", e.getTime(), "type", e.getType().name(), "source", e.getSource()==null ? "" : e.getSource().getName()));
        audit.put("native_events", events);
        Files.writeString(root.resolve("results/native_audit.json"), Json.createObjectBuilder(audit).build().toString() + "\n");
        try (var out = new PrintWriter(Files.newBufferedWriter(root.resolve("results/native_booster.csv")))) {
            out.println("time_s,altitude_agl_m,east_m,north_m,vx_mps,vy_mps,vz_mps,mass_kg");
            for (int i = 0; i < b.getLength(); i++) {
                out.printf("%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g%n", b.get(TYPE_TIME).get(i), b.get(TYPE_ALTITUDE).get(i), b.get(TYPE_POSITION_X).get(i), b.get(TYPE_POSITION_Y).get(i), b.get(TYPE_VELOCITY_X).get(i), b.get(TYPE_VELOCITY_Y).get(i), b.get(TYPE_VELOCITY_Z).get(i), b.get(TYPE_MASS).get(i));
            }
        }
        System.out.println("AUDIT " + Json.createObjectBuilder(audit).build().toString());
        System.exit(0);
    }
}
