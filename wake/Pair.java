package local.jarvis.samsung;
import android.content.*;
import android.net.Uri;
import android.os.*;
import java.io.*;
public class Pair extends ContentProvider{
 public boolean onCreate(){return true;}
 public ParcelFileDescriptor openFile(Uri uri,String mode)throws FileNotFoundException{
  if(Binder.getCallingUid()!=2000||!"w".equals(mode)||!"/setup".equals(uri.getPath()))throw new SecurityException();
  return ParcelFileDescriptor.open(new File(getContext().getFilesDir(),"pair"),ParcelFileDescriptor.MODE_CREATE|ParcelFileDescriptor.MODE_TRUNCATE|ParcelFileDescriptor.MODE_WRITE_ONLY);
 }
 public String getType(Uri u){return null;}
 public android.database.Cursor query(Uri u,String[] a,String b,String[] c,String d){return null;}
 public Uri insert(Uri u,ContentValues c){return null;}
 public int delete(Uri u,String a,String[] b){return 0;}
 public int update(Uri u,ContentValues c,String a,String[] b){return 0;}
}
