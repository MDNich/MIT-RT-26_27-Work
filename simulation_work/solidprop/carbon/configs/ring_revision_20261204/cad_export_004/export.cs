using System;
using System.IO;
using System.Collections.Generic;
using SolidWorks.Interop.sldworks;
public class RingExport {
 public static object Run(string root,string dest) {
  File.AppendAllText(Path.Combine(dest,"stages.txt"),"Attach existing SolidWorks\n");
  var sw=(ISldWorks)System.Runtime.InteropServices.Marshal.GetActiveObject("SldWorks.Application");
  var report=new Dictionary<string,object>();
  report["solidworks_process_id"]=sw.GetProcessID(); report["solidworks_revision"]=sw.RevisionNumber(); File.AppendAllText(Path.Combine(dest,"stages.txt"),"Revision read\n");
  var parts=new List<object>();
  foreach(string name in new[]{"iris-prop-bst-nozzlecarrier-v1.SLDPRT","iris-prop-frr-v1.SLDPRT"}){
   string path=Path.Combine(root,name),outpath=Path.Combine(dest,Path.GetFileNameWithoutExtension(name)+".STEP");
   if(File.Exists(outpath))throw new Exception("Preserve existing STEP "+outpath);
   File.AppendAllText(Path.Combine(dest,"stages.txt"),"Open "+name+"\n");
   int err=0,warn=0;
   IModelDoc2 doc=(IModelDoc2)sw.GetOpenDocumentByName(path);
   if(doc==null)doc=(IModelDoc2)sw.OpenDoc6(path,1,3,"",ref err,ref warn);
   if(doc==null)throw new Exception("OpenDoc6 failed "+name+" errors="+err+" warnings="+warn);
   var part=new Dictionary<string,object>();part["source"]=name;part["load_errors"]=err;part["load_warnings"]=warn;
   part["configurations"]=doc.GetConfigurationNames();
   var bodies=new List<object>();
   foreach(object obj in (object[])((IPartDoc)doc).GetBodies2(0,false)){
    var b=(IBody2)obj;var row=new Dictionary<string,object>();row["name"]=b.Name;row["approx_box_m"]=b.GetBodyBox();row["mass_properties_at_unit_density"]=b.GetMassProperties(1.0);bodies.Add(row);
   }
   part["solid_bodies"]=bodies; File.AppendAllText(Path.Combine(dest,"stages.txt"),"Bodies read\n");
   int ae=0;sw.ActivateDoc3(doc.GetTitle(),false,0,ref ae);doc=(IModelDoc2)sw.ActiveDoc;doc.ClearSelection2(true);
   File.AppendAllText(Path.Combine(dest,"stages.txt"),"Export STEP\n");
   int se=0,swarn=0;bool ok=doc.Extension.SaveAs(outpath,0,1,null,ref se,ref swarn);
   part["export_ok"]=ok;part["export_errors"]=se;part["export_warnings"]=swarn;part["step_path"]=outpath;parts.Add(part);
   if(!ok||se!=0)throw new Exception("STEP export failed "+name+" error="+se);
   sw.CloseDoc(doc.GetTitle());
  }
  report["parts"]=parts;return report;
 }
}

public class ExportProgram {
 [STAThread]
 public static int Main(string[] args) {
  try {var result=RingExport.Run(args[0],args[1]); var j=new System.Web.Script.Serialization.JavaScriptSerializer();File.WriteAllText(Path.Combine(args[1],"cad_export.json"),j.Serialize(result)); File.WriteAllText(Path.Combine(args[1],"export_complete.txt"),DateTime.UtcNow.ToString("o"));return 0;}
  catch(Exception e){File.WriteAllText(Path.Combine(args[1],"native_error.txt"),e.ToString());return 1;}
 }
}
