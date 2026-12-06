import com.google.inject.*;
import com.google.inject.util.Modules;
import jakarta.json.Json;
import info.openrocket.core.database.motor.*;
import info.openrocket.core.file.*;
import info.openrocket.core.file.motor.RASPMotorLoader;
import info.openrocket.core.plugin.PluginModule;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import info.openrocket.core.simulation.listeners.AbstractSimulationListener;
import info.openrocket.core.startup.Application;
import info.openrocket.core.util.Coordinate;
import info.openrocket.core.util.GeodeticComputationStrategy;
import info.openrocket.swing.startup.GuiModule;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import static info.openrocket.core.simulation.FlightDataType.*;

/** Both native stages, launch to ground: main-only booster, source sustainer recovery. */
public class NativeRecovery {
    static class Wind extends AbstractSimulationListener {
        final double speed, from, gain, turn;
        boolean handoffMode;
        final Map<String,Map<String,Object>> handoffs = new HashMap<>();
        Wind(double s,double f,double g,double t){speed=s;from=f;gain=g;turn=t;}
        @Override public Coordinate preWindModel(SimulationStatus s) {
            double f=Math.max(0,Math.min(1,(s.getRocketPosition().z-10)/(16000*.3048-10)));
            double v=speed*(1+(gain-1)*f),a=from+turn*f;
            // OpenRocket adds this meteorological FROM vector to ground velocity.
            return new Coordinate(v*Math.sin(a),v*Math.cos(a),0);
        }
        @Override public boolean preStep(SimulationStatus status) throws info.openrocket.core.simulation.exception.SimulationException {
            if (!handoffMode || status.getDeployedRecoveryDevices().isEmpty()) return true;
            String stage=status.getConfiguration().isStageActive(1)?"Booster":"Sustainer";
            var h=new LinkedHashMap<String,Object>();
            h.put("time_s",status.getSimulationTime());
            h.put("east_m",status.getRocketPosition().x);h.put("north_m",status.getRocketPosition().y);h.put("height_m",status.getRocketPosition().z);
            h.put("vx_mps",status.getRocketVelocity().x);h.put("vy_mps",status.getRocketVelocity().y);h.put("vz_mps",status.getRocketVelocity().z);
            h.put("mass_kg",status.getFlightDataBranch().getLast(TYPE_MASS));
            h.put("initial_cda_m2",status.getDeployedRecoveryDevices().stream().mapToDouble(d->d.getCD()*d.getArea()).sum());
            handoffs.putIfAbsent(stage,h);
            status.getEventQueue().clear();status.addEvent(new FlightEvent(FlightEvent.Type.SIMULATION_END,status.getSimulationTime()));
            return false;
        }
        @Override public boolean isSystemListener(){return true;}
    }
    static double at(FlightDataBranch b,FlightDataType type,double t){
        var times=b.get(TYPE_TIME);var values=b.get(type);
        for(int i=0;i<times.size();i++)if(times.get(i)>=t){
            if(i==0||times.get(i)==t)return values.get(i);
            double f=(t-times.get(i-1))/(times.get(i)-times.get(i-1));
            return values.get(i-1)+f*(values.get(i)-values.get(i-1));
        }
        return values.get(values.size()-1);
    }
    public static void main(String[] args)throws Exception {
        Locale.setDefault(Locale.US);
        Path root=Path.of(args[0]),cases=Path.of(args[1]),output=Path.of(args[2]);
        double dt=args.length>3?Double.parseDouble(args[3]):.05;
        boolean handoffMode=args.length>4 && args[4].equals("handoff");
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        System.setProperty("openrocket.bypass.presets","true");
        System.setProperty("openrocket.bypass.motors","true");
        var db=new ThrustCurveMotorSetDatabase();var gui=new GuiModule();
        Application.setInjector(Guice.createInjector(Modules.override(gui).with(new AbstractModule(){
            protected void configure(){bind(ThrustCurveMotorSetDatabase.class).toInstance(db);bind(MotorDatabase.class).toInstance(db);}
        }),new PluginModule()));gui.startLoader();
        for(String name:List.of("booster_17_cdr.eng","sustainer_4_cdr.eng"))try(var f=Files.newInputStream(root.resolve("inputs/"+name))){
            for(var d:new RASPMotorLoader().load(f,name))db.addMotor(d.build());
        }
        if(args.length>4 && args[4].equals("atmosphere")) {
            var doc=new GeneralRocketLoader(root.resolve("inputs/Iris-iteration6-compute.ork").toFile()).load();
            var atmosphere=doc.getSimulation(0).getOptions().toSimulationConditions().getAtmosphericModel();
            try(var atm=new PrintWriter(Files.newBufferedWriter(root.resolve("inputs/native-atmosphere.csv")))) {
                atm.println("altitude_msl_m,temperature_k,pressure_pa");
                for(int z=0;z<=40000;z+=500) {
                    var a=atmosphere.getConditions(z);atm.printf("%.17g,%.17g,%.17g%n",(double)z,a.getTemperature(),a.getPressure());
                }
            }
            System.exit(0);
        }
        var lines=Files.readAllLines(cases);long start=System.nanoTime();
        try(var out=new PrintWriter(Files.newBufferedWriter(output))){
            for(int i=1;i<lines.size();i++){
                String[] c=lines.get(i).split(",");
                var doc=new GeneralRocketLoader(root.resolve("inputs/Iris-iteration6-compute.ork").toFile()).load();
                var sim=doc.getSimulation(0);var cfg=sim.getActiveConfiguration();
                var digests=new HashSet<String>();
                for(var m:cfg.getActiveMotors())digests.add(m.getMotor().getDigest());
                if(!digests.equals(Set.of("066822f32352a554bc272a1a2ff5dc0e","86c6facdbe79d4108b94d1620fd3ea9c")))throw new IllegalStateException("Motor mismatch");
                if(!sim.getSimulationExtensions().isEmpty())throw new IllegalStateException("Unexpected extension");
                for(var comp:cfg.getRocket())if(comp instanceof Parachute p){
                    if(!p.isMassOverridden()||p.getOverrideMass()!=0)throw new IllegalStateException("Recovery mass budget changed");
                    if(p.getStageNumber()==1){
                        var d=p.getDeploymentConfigurations().getDefault().clone();
                        d.setDeployEvent(DeploymentConfiguration.DeployEvent.NEVER);
                        if(p.getName().equals("Boost Main Parachute")){
                            p.setDiameter(3.048);p.setCD(1.6);p.setLineCount(6);p.setLineLength(3.048);
                            d.setDeployEvent(DeploymentConfiguration.DeployEvent.APOGEE);d.setDeployDelay(0);
                        }
                        p.getDeploymentConfigurations().set(cfg.getFlightConfigurationID(),d);
                    }else if(p.getStageNumber()==0){
                        var d=p.getDeploymentConfigurations().get(cfg.getFlightConfigurationID());
                        boolean main=p.getName().equals("Sus Main Parachute");
                        if(Math.abs(p.getDiameter()-(main?2.511552:1.2192))>1e-10||Math.abs(p.getCD()-(main?1.6:.55))>1e-10)
                            throw new IllegalStateException("Sustainer canopy mismatch");
                        if(d.getDeployEvent()!=(main?DeploymentConfiguration.DeployEvent.ALTITUDE:DeploymentConfiguration.DeployEvent.APOGEE)||d.getDeployDelay()!=0)
                            throw new IllegalStateException("Sustainer event mismatch");
                        if(main&&Math.abs(d.getDeployAltitude()-457.2)>1e-8)throw new IllegalStateException("Sustainer main altitude mismatch");
                    }
                }
                var o=sim.getOptions();o.setRandomSeed(12345);o.setTimeStep(dt);o.setLaunchRodLength(6.096);
                if(Math.abs(o.getLaunchLatitude()-35.34754011132535)>1e-10 ||
                   Math.abs(o.getLaunchLongitude()+117.8102016098921)>1e-10 ||
                   Math.abs(o.getLaunchAltitude()-624.2304)>1e-8 || o.isISAAtmosphere() ||
                   Math.abs(o.getLaunchTemperature()-305.37222222222226)>1e-8 ||
                   Math.abs(o.getLaunchPressure()-96512.0865)>1e-6 ||
                   o.getGeodeticComputation()!=GeodeticComputationStrategy.SPHERICAL)
                    throw new IllegalStateException("Iteration 6 FAR launch conditions changed");
                o.getAverageWindModel().setAverage(0);o.getAverageWindModel().setStandardDeviation(0);
                o.setWindModelType(info.openrocket.core.models.wind.WindModelType.AVERAGE);
                var wind=new Wind(Double.parseDouble(c[2]),Double.parseDouble(c[3]),Double.parseDouble(c[4]),Double.parseDouble(c[5]));
                wind.handoffMode=handoffMode;sim.simulate(wind);
                for(String stage:List.of("Booster","Sustainer")){
                    FlightDataBranch b=null;
                    for(var br:sim.getSimulatedData().getBranches())if(br.getName().equals(stage))b=br;
                    boolean found=b!=null;if(!found)b=sim.getSimulatedData().getBranch(0);
                    var result=new LinkedHashMap<String,Object>();
                    result.put("regime",c[0]);result.put("case_id",c[1]);result.put("stage",stage);result.put("branch_found",found);
                    result.put("wind10_mps",Double.parseDouble(c[2]));result.put("wind_from_rad",Double.parseDouble(c[3]));
                    result.put("aloft_gain",Double.parseDouble(c[4]));result.put("turn_rad",Double.parseDouble(c[5]));
                    var events=new ArrayList<Map<String,Object>>();var deployments=new ArrayList<String>();
                    for(var e:b.getEvents())if(e.getType()!=FlightEvent.Type.ALTITUDE){
                        var event=new LinkedHashMap<String,Object>();event.put("type",e.getType().name());event.put("time_s",e.getTime());
                        event.put("source",e.getSource()==null?"":e.getSource().getName());event.put("data",String.valueOf(e.getData()));
                        event.put("height_m",at(b,TYPE_ALTITUDE,e.getTime()));events.add(event);
                        if(e.getType()==FlightEvent.Type.RECOVERY_DEVICE_DEPLOYMENT)deployments.add(e.getSource().getName());
                    }
                    result.put("events",events);
                    var expected=stage.equals("Booster")?List.of("Boost Main Parachute"):List.of("Sus Drogue Parachute","Sus Main Parachute");
                    boolean complete=found&&b.getLastEvent(FlightEvent.Type.GROUND_HIT)!=null&&b.getLastEvent(FlightEvent.Type.APOGEE)!=null&&deployments.equals(expected)&&b.getLastEvent(FlightEvent.Type.SIM_ABORT)==null;
                    result.put("outcome",complete?"complete":"aborted_or_incomplete");result.put("deployments",deployments);
                    if(handoffMode && wind.handoffs.containsKey(stage) && b.getLastEvent(FlightEvent.Type.SIM_ABORT)==null) {
                        result.put("outcome","handoff");result.put("handoff",wind.handoffs.get(stage));
                    }
                    if(complete || (handoffMode && wind.handoffs.containsKey(stage))){
                        int apex=0;for(int j=1;j<b.getLength();j++)if(b.get(TYPE_ALTITUDE).get(j)>b.get(TYPE_ALTITUDE).get(apex))apex=j;
                        result.put("apogee_time_s",b.get(TYPE_TIME).get(apex));result.put("apogee_agl_m",b.get(TYPE_ALTITUDE).get(apex));
                        result.put("apogee_east_m",b.get(TYPE_POSITION_X).get(apex));result.put("apogee_north_m",b.get(TYPE_POSITION_Y).get(apex));
                        if(complete) {
                            result.put("landing_time_s",b.getLast(TYPE_TIME));result.put("landing_east_m",b.getLast(TYPE_POSITION_X));result.put("landing_north_m",b.getLast(TYPE_POSITION_Y));
                            result.put("landing_vertical_mps",-b.getLast(TYPE_VELOCITY_Z));result.put("landing_mass_kg",b.getLast(TYPE_MASS));
                        }
                        if(!handoffMode && c[0].equals("calm"))try(var tr=new PrintWriter(Files.newBufferedWriter(root.resolve("results/"+stage.toLowerCase()+"-calm-dt"+dt+".csv")))){
                            tr.println("time_s,altitude_agl_m,east_m,north_m,vx_mps,vy_mps,vz_mps,mass_kg");
                            for(int j=0;j<b.getLength();j++)tr.printf("%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g,%.12g%n",b.get(TYPE_TIME).get(j),b.get(TYPE_ALTITUDE).get(j),b.get(TYPE_POSITION_X).get(j),b.get(TYPE_POSITION_Y).get(j),b.get(TYPE_VELOCITY_X).get(j),b.get(TYPE_VELOCITY_Y).get(j),b.get(TYPE_VELOCITY_Z).get(j),b.get(TYPE_MASS).get(j));
                        }
                    }
                    out.println(Json.createObjectBuilder(result).build());out.flush();
                }
                if(i%10==0||i==lines.size()-1)System.err.printf("%d/%d in %.1f s%n",i,lines.size()-1,(System.nanoTime()-start)/1e9);
            }
        }System.exit(0);
    }
}
