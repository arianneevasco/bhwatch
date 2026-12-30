import os
import urllib.error
import urllib.request

from django.core.management.base import BaseCommand, CommandError

from apps.activation import storage


class Command(BaseCommand):
    help = "Upload, read and delete a dummy file in private storage."

    def handle(self, *args, **options):
        key = "check/dummy.png"
        storage.save(key, b"dummy", "image/png")
        try:
            if storage.read(key) != b"dummy":
                raise CommandError("The file read back is different.")
            self.stdout.write("Upload and read: OK")

            base = os.environ["SUPABASE_S3_ENDPOINT"].removesuffix("/s3")
            url = f"{base}/object/public/{os.environ['SUPABASE_S3_BUCKET']}/{key}"
            try:
                urllib.request.urlopen(url, timeout=15)
            except urllib.error.HTTPError:
                self.stdout.write("Public access refused: OK")
            else:
                raise CommandError("The file is public! Make the bucket private.")
        finally:
            storage.delete(key)
            self.stdout.write("Dummy file deleted.")